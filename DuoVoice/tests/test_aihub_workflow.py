import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np

from tests.test_aihub_artifacts import model_fixture


class HubJob:
    def __init__(self, identifier, success=True):
        self.job_id, self.url = identifier, f"https://workbench.aihub.qualcomm.com/jobs/{identifier}"
        self.success = success

    def get_status(self):
        return SimpleNamespace(code="SUCCESS" if self.success else "FAILED", success=self.success,
                               finished=True, message="" if self.success else "converter rejected graph")

    def get_target_model(self):
        return SimpleNamespace(input_spec={None: [SimpleNamespace(name='x', dtype='float32', shape=(1, 300000))]})

    def download_target_model(self, filename):
        Path(filename).write_bytes(b"compiled artifact from isolated SDK boundary")
        return filename

    def download_output_data(self):
        return {"output_0": [np.ones((1, 300000), np.float32)]}

    def download_profile(self):
        return {"execution_summary": {"estimated_inference_time": 1200}}


class HubService:
    def __init__(self, compile_success=True):
        self.compile_success = compile_success
        self.calls = []
        self.jobs = {}
        self.arguments = []

    def get_devices(self, **kwargs):
        return [SimpleNamespace(name="Samsung Galaxy S23", os="13", attributes=["chipset:sm8550"])]

    def _submit(self, kind, success=True):
        self.calls.append(kind)
        job = HubJob(f"{kind}_{len(self.calls)}", success)
        self.jobs[job.job_id] = job
        return job

    def submit_compile_job(self, **kwargs):
        self.arguments.append(("compile", kwargs))
        return self._submit("compile", self.compile_success)

    def submit_quantize_job(self, **kwargs):
        return self._submit("quantize")

    def submit_inference_job(self, **kwargs):
        self.arguments.append(("inference", kwargs))
        return self._submit("inference")

    def submit_profile_job(self, **kwargs):
        self.arguments.append(("profile", kwargs))
        return self._submit("profile")

    def get_job(self, identifier):
        return self.jobs[identifier]


class HubWorkflowTests(unittest.TestCase):
    def test_missing_optional_sdk_does_not_invent_a_version(self):
        from importlib.metadata import PackageNotFoundError
        from runtime.aihub_workflow import AIHubWorkflow
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            model, _, _ = self.fixture(root)
            with patch("runtime.aihub_workflow.importlib.metadata.version",
                       side_effect=PackageNotFoundError("qai-hub")):
                run = AIHubWorkflow(HubService(), model, root / "run")
            self.assertIsNone(run.report["configuration"]["sdk_version"])

    def fixture(self, root):
        path = root / "model.onnx"
        model_fixture(path)
        entries = {"x": [np.ones((1, 300000), np.float32)]}
        reference = {"v11": [np.ones((1, 300000), np.float32)]}
        return path, entries, reference

    def test_int8_workflow_really_quantizes_then_compiles_and_checks_outputs(self):
        from runtime.aihub_workflow import AIHubWorkflow
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            model, inputs, reference = self.fixture(root)
            client = HubService()
            run = AIHubWorkflow(client, model, root / "run", precision="int8")
            sdk_boundary = SimpleNamespace(QuantizeDtype=SimpleNamespace(INT8="int8", INT16="int16"))
            with patch.dict('sys.modules', {'qai_hub': sdk_boundary}):
                result = run.run(inputs, inputs, reference, calibration_ids=["cal"], evaluation_ids=["heldout"])
            self.assertTrue(result["passed"])
            self.assertEqual(client.calls, ["compile", "quantize", "compile", "inference", "profile"])
            self.assertEqual(result["parity"]["v11"]["max_abs_error"], 0)

    def test_failed_compile_is_persisted_and_never_profiles_or_infers(self):
        from runtime.aihub_workflow import AIHubWorkflow
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            model, inputs, reference = self.fixture(root)
            client = HubService(compile_success=False)
            result = AIHubWorkflow(client, model, root / "run").run(inputs, inputs, reference)
            self.assertFalse(result["passed"])
            self.assertEqual(client.calls, ["compile"])
            saved = json.loads((root / "run/manifest.json").read_text())
            self.assertEqual(saved["stages"]["compile"]["status"], "FAILED")

    def test_resume_rejects_different_source_instead_of_reusing_stale_jobs(self):
        from runtime.aihub_workflow import AIHubWorkflow
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            model, inputs, reference = self.fixture(root)
            client = HubService()
            AIHubWorkflow(client, model, root / "run").run(inputs, inputs, reference)
            graph = __import__("onnx").load(model)
            graph.doc_string = "changed source"
            __import__("onnx").save(graph, model)
            with self.assertRaises(ValueError):
                AIHubWorkflow(client, model, root / "run", resume=True)

    def test_calibration_and_heldout_ids_must_not_overlap(self):
        from runtime.aihub_workflow import AIHubWorkflow
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            model, inputs, reference = self.fixture(root)
            with self.assertRaises(ValueError):
                AIHubWorkflow(HubService(), model, root / "run").run(
                    inputs, inputs, reference, calibration_ids=["same"], evaluation_ids=["same"])

    def test_nonfinite_or_wrong_shaped_outputs_do_not_pass(self):
        from runtime.aihub_workflow import compare_outputs
        reference = {"out": [np.ones((2,), np.float32)]}
        self.assertFalse(compare_outputs(reference, {"out": [np.array([np.nan, 1])]}, .1)["passed"])
        self.assertFalse(compare_outputs(reference, {"out": [np.ones(3)]}, .1)["passed"])

    def test_resume_recovers_deleted_download_instead_of_claiming_missing_evidence(self):
        from runtime.aihub_workflow import AIHubWorkflow
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            model, inputs, reference = self.fixture(root)
            client = HubService()
            AIHubWorkflow(client, model, root / "run").run(inputs, inputs, reference)
            (root / "run/compile.dlc").unlink()
            result = AIHubWorkflow(client, model, root / "run", resume=True).run(inputs, inputs, reference)
            self.assertTrue(result["passed"])
            self.assertTrue((root / "run/compile.dlc").is_file())

    def test_cpu_target_explicitly_selects_cpu_at_compile_and_execution(self):
        from runtime.aihub_workflow import AIHubWorkflow
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            model, inputs, reference = self.fixture(root)
            client = HubService()
            AIHubWorkflow(client, model, root / 'run', target='onnx_cpu').run(inputs, inputs, reference)
            for stage, arguments in client.arguments:
                self.assertIn('--compute_unit cpu', arguments['options'], stage)
                self.assertNotIn('--onnx_execution_providers=cpu', arguments['options'])

    def test_default_output_names_map_by_documented_onnx_output_order(self):
        from runtime.aihub_workflow import canonical_outputs
        a, b = np.ones(2), np.zeros(3)
        values, mapping = canonical_outputs({'output_1': [b], 'output_0': [a]}, ['first', 'second'])
        self.assertIs(values['first'][0], a)
        self.assertIs(values['second'][0], b)
        self.assertEqual(mapping, {'output_0': 'first', 'output_1': 'second'})
        with self.assertRaises(ValueError):
            canonical_outputs({'unknown': [a]}, ['first'])

    def test_qnn_int64_io_is_safely_cast_to_match_truncate_compile_flag(self):
        from runtime.aihub_workflow import execution_inputs
        values = {'input_ids': [np.array([[7, 256001]], np.int64)]}
        converted, names = execution_inputs(values, truncate_int64=True)
        self.assertEqual(converted['input_ids'][0].dtype, np.int32)
        np.testing.assert_array_equal(converted['input_ids'][0], values['input_ids'][0])
        self.assertEqual(values['input_ids'][0].dtype, np.int64)
        self.assertEqual(names, ['input_ids'])
        unchanged, names = execution_inputs(values, truncate_int64=False)
        self.assertIs(unchanged['input_ids'][0], values['input_ids'][0])
        with self.assertRaises(OverflowError):
            execution_inputs({'ids': [np.array([2**40], np.int64)]}, truncate_int64=True)

    def test_retry_can_be_limited_to_a_stage_without_resubmitting_other_failures(self):
        from runtime.aihub_workflow import AIHubWorkflow
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            model, inputs, reference = self.fixture(root)
            client = HubService()
            run = AIHubWorkflow(client, model, root / 'run')
            run.run(inputs, inputs, reference)
            for stage in ['inference', 'profile']:
                identifier = run.report['stages'][stage]['job_id']
                client.jobs[identifier].success = False
                run.report['stages'][stage]['status'] = 'FAILED'
            run._save()
            result = AIHubWorkflow(client, model, root / 'run', resume=True,
                                   retry_stages=['inference']).run(inputs, inputs, reference)
            self.assertEqual(client.calls.count('inference'), 2)
            self.assertEqual(client.calls.count('profile'), 1)
            self.assertFalse(result['passed'])

    def test_execution_order_and_dtype_follow_compiled_model_io_metadata(self):
        from runtime.aihub_workflow import align_inputs_to_target
        entries = {'token_embeddings': [np.ones((1, 2, 3), np.float32)],
                   'input_ids': [np.ones((1, 2), np.int32)]}
        model = SimpleNamespace(input_spec={None: [
            SimpleNamespace(name='input_ids', dtype='int32', shape=(1, 2)),
            SimpleNamespace(name='token_embeddings', dtype='float32', shape=(1, 2, 3))]})
        aligned = align_inputs_to_target(entries, model)
        self.assertEqual(list(aligned), ['input_ids', 'token_embeddings'])
        self.assertIs(aligned['input_ids'][0], entries['input_ids'][0])
        with self.assertRaises(ValueError):
            align_inputs_to_target({'input_ids': entries['input_ids']}, model)
        with self.assertRaises(ValueError):
            align_inputs_to_target({**entries, 'input_ids': [np.ones((1, 2), np.int64)]}, model)


if __name__ == "__main__":
    unittest.main()
