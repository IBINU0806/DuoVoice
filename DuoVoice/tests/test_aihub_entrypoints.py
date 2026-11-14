import tempfile
import runpy
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from tests.test_aihub_artifacts import model_fixture


class LegacyEntrypointTests(unittest.TestCase):
    def test_connection_uses_environment_or_sdk_credentials(self):
        from check_qualcomm_connection import check_ai_hub

        for token in ('test-environment-credential', ''):
            with self.subTest(credentials='environment' if token else 'sdk'):
                expected = token or 'test-sdk-credential'

                class Client:
                    def __init__(self, config=None):
                        self.token = config.token if config else 'test-sdk-credential'

                    def get_devices(self, name):
                        if self.token != expected:
                            raise RuntimeError('Invalid test credentials')
                        return [SimpleNamespace(name=name, attributes=['framework:qnn'])]

                sdk = SimpleNamespace(Client=Client, ClientConfig=lambda token, **kw: SimpleNamespace(token=token))
                with patch.dict('sys.modules', {'qai_hub': sdk}), \
                     patch.dict('os.environ', {'QUALCOMM_AI_HUB_API_TOKEN': token}), \
                     redirect_stdout(StringIO()):
                    self.assertTrue(check_ai_hub())

    def test_root_runners_delegate_without_untrained_models_or_cloud_import_side_effects(self):
        scripts = ['run_qualcomm_workflow.py', 'run_qdc_benchmark.py', 'run_multidevice_benchmark.py']
        for script in scripts:
            with self.subTest(script=script), \
                 patch('runtime.aihub_workflow.main') as verified, \
                 patch.dict('sys.modules', {'qai_hub': None}):
                runpy.run_path(str(Path(__file__).resolve().parents[1] / script), run_name='__main__')
                verified.assert_called_once_with()

    def test_legacy_quantize_api_requires_the_verified_workflow(self):
        from runtime.export_qnn import QNNModelExporter
        with tempfile.TemporaryDirectory() as directory:
            model = Path(directory) / 'model.onnx'
            model_fixture(model)
            with patch.dict('sys.modules', {'qai_hub': None}):
                with self.assertRaisesRegex(RuntimeError, 'aihub_workflow'):
                    QNNModelExporter().quantize_and_compile(model, 'component')

    def test_export_only_script_cannot_bypass_verified_submission(self):
        from runtime.export_real_models import submit_components
        with tempfile.TemporaryDirectory() as directory:
            model = Path(directory) / 'model.onnx'
            model_fixture(model)
            with patch.dict('sys.modules', {'qai_hub': None}):
                with self.assertRaisesRegex(RuntimeError, 'aihub_workflow'):
                    submit_components([model], 'Samsung Galaxy S23', False)


if __name__ == '__main__':
    unittest.main()
