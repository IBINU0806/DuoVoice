"""Phase 3 contracts: offline gating, genuine evidence and missing human review."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
import subprocess
import shutil
import hashlib
import csv
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


class CampusEvidenceTests(unittest.TestCase):
    def module(self):
        path = ROOT / 'campus_8550/evidence.py'
        self.assertTrue(path.is_file(), 'Phase 3 evidence workflow is missing')
        spec = importlib.util.spec_from_file_location('campus_evidence', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_offline_gate_rejects_live_link_and_does_not_claim_missing_sysfs_offline(self):
        module = self.module()
        with tempfile.TemporaryDirectory() as directory:
            net = Path(directory)
            for name, state, carrier in [('lo', 'unknown', '1'), ('eth0', 'up', '1')]:
                (net / name).mkdir()
                (net / name / 'operstate').write_text(state)
                (net / name / 'carrier').write_text(carrier)
            snapshot = module.network_snapshot(net)
            self.assertFalse(snapshot['disconnected'])
            self.assertEqual(snapshot['active_interfaces'], ['eth0'])
            (net / 'eth0/operstate').write_text('down')
            (net / 'eth0/carrier').write_text('0')
            self.assertTrue(module.network_snapshot(net)['disconnected'])
            self.assertFalse(module.network_snapshot(net / 'missing')['disconnected'])

    def test_export_fills_all_five_areas_without_fabricating_quality_or_ux(self):
        module = self.module()
        with tempfile.TemporaryDirectory() as directory:
            suite = Path(directory)
            session = suite / 'session_01'
            session.mkdir()
            def rows(name, values):
                (session / name).write_text(''.join(json.dumps(v) + '\n' for v in values), encoding='utf-8')
            rows('execution_manifest.jsonl', [{'input_attempt_id':'1','sample_id':'v1','pair':'vi-zh',
                 'warmup':False,'source_reference':'Không bật máy','target_reference':'不要开机'}])
            rows('input_results.jsonl', [{'input_attempt_id':'1','status':'ok','warmup':False}])
            rows('utterance_timings.jsonl', [{'input_attempt_id':'1','sample_id':'v1','source_pair':'vi-zh',
                 'warmup':False,'status':'ok','transcript':'Không bật máy','translation':'不要开机',
                 'timing_ms':{'asr_ms':100,'nmt_ms':200,'tts_ms':50,'speech_end_to_waveform_ms':900}}])
            (session / 'run_metadata.json').write_text(json.dumps({'run_id':'session_01',
                'status':'complete','planned_inputs':1,'planned_steady_inputs':1}), encoding='utf-8')
            (suite / 'run_plan.json').write_text('{"requested_sessions":1}')
            (suite / 'run_status.json').write_text('[{"session":"session_01","exit_code":0}]')
            (suite / 'sizes').mkdir()
            (suite / 'sizes/model_sizes.json').write_text('{"all_model_resources_bytes":1000,"model_groups":{}}')
            measured=suite/'measurements/session_01'; measured.mkdir(parents=True)
            (measured/'measurement.json').write_text('{"process_tree_peak_rss_bytes":2000,"exit_code":0}')
            (suite/'campus_context.json').write_text('{"context":"pc","offline_required":false}')
            report=module.export(suite)
            self.assertEqual(len(list(suite.glob('0*.json'))), 5)
            quality=json.loads((suite/'01_translation_quality.json').read_text(encoding='utf-8'))
            self.assertIsNone(quality['scores'])
            self.assertEqual(quality['n_unreviewed'],1)
            ux=json.loads((suite/'05_device_operation_ux.json').read_text(encoding='utf-8'))
            self.assertFalse(ux['completed'])
            self.assertFalse(report['submission_evidence_complete'])
            self.assertIn('quality_review',report['pending'])
            self.assertIn('live_demo',report['pending'])
            self.assertIn('video',report['pending'])
            table=(suite/'TABLE_3.md').read_text(encoding='utf-8')
            self.assertIn('900',table)
            self.assertIn('01_translation_quality.json',table)
            self.assertTrue((suite/'SUBMISSION_DRAFT.md').is_file())
            self.assertTrue((suite/'checksums.sha256').is_file())
            finish = ROOT/'campus_8550/Finish-Evidence.ps1'
            self.assertTrue(finish.is_file(), 'Laptop evidence finalizer is missing')
            if sys.platform == 'win32':
                result = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass',
                    '-File', str(finish), '-Suite', str(suite), '-Python', sys.executable],
                    capture_output=True, text=True, encoding='utf-8')
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(module.verify_checksums(suite), [])
                with (suite/'quality_review.csv').open(encoding='utf-8-sig', newline='') as stream:
                    reader = csv.DictReader(stream)
                    fields, review = reader.fieldnames, list(reader)
                review[0].update(reviewer='Bilingual reviewer', method='Audio and text review',
                                 accuracy='4', clarity='4', naturalness='3', notes='Meaning retained')
                with (suite/'quality_review.csv').open('w', encoding='utf-8-sig', newline='') as stream:
                    writer = csv.DictWriter(stream, fieldnames=fields)
                    writer.writeheader(); writer.writerows(review)
                result = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass',
                    '-File', str(finish), '-Suite', str(suite), '-Python', sys.executable],
                    capture_output=True, text=True, encoding='utf-8')
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(json.loads((suite/'01_translation_quality.json').read_text(encoding='utf-8'))['n_reviewed'], 1)
                (measured/'measurement.json').write_text('{"process_tree_peak_rss_bytes":999999999,"exit_code":0}')
                result = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass',
                    '-File', str(finish), '-Suite', str(suite), '-Python', sys.executable],
                    capture_output=True, text=True, encoding='utf-8')
                self.assertNotEqual(result.returncode, 0, 'Finalizer must reject changed raw evidence before resealing')
                self.assertEqual(json.loads((suite/'04_peak_memory.json').read_text(encoding='utf-8'))['peak_ram_bytes'], 2000)

    def test_cli_rejects_invalid_run_budget_before_loading_models(self):
        module=self.module()
        with self.assertRaises(ValueError):
            module.validate_plan(runs=0,limit=10)
        with self.assertRaises(ValueError):
            module.validate_plan(runs=3,limit=0)

    def test_preparation_model_size_checksum_includes_final_scope_note(self):
        module=self.module()
        from campus_8550.campus import seal
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); pack=root/'pack'; project=root/'project'; pack.mkdir()
            data=pack/'testdata'; data.mkdir()
            (data/'audio.wav').write_bytes(b'fixture-audio')
            (data/'dataset.jsonl').write_text(json.dumps({'sample_id':'one','pair':'vi-zh',
                'source_audio':'audio.wav','source_audio_sha256':hashlib.sha256(b'fixture-audio').hexdigest(),
                'source_reference':'xin chao','target_reference':'ni hao'})+'\n',encoding='utf-8')
            for group in ['ct2/phowhisper-small-int8','hf/whisper-small','hf/nllb-200-distilled-600M','tts']:
                folder=project/'models'/group; folder.mkdir(parents=True)
                (folder/'model.bin').write_bytes(b'weights')
            seal(pack,{'build_id':'fixture'})
            with patch.object(module,'ROOT',project),patch.object(module,'probe',return_value={'platform':'fixture'}):
                suite=module.prepare(pack,root/'suite','pc')
            sizes=json.loads((suite/'sizes/model_sizes.json').read_text(encoding='utf-8'))
            self.assertIn('scope_note',sizes['installation'])
            self.assertEqual(module.verify_checksums(suite/'sizes'),[])

    def test_live_demo_does_not_pass_from_timer_alone_or_cached_playback(self):
        path=ROOT/'campus_8550/live_demo.py'
        self.assertTrue(path.is_file(),'Live Phase 3 demo recorder is missing')
        spec=importlib.util.spec_from_file_location('campus_live',path)
        module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        records=[{'pair':pair,'tts_backend':'piper','playback_started':True} for pair in ['vi-zh']*3+['zh-vi']*3]
        self.assertEqual(module.demo_outcome(1800,records,{'vi-zh','zh-vi'},True,True),'completed')
        self.assertNotEqual(module.demo_outcome(1800,[],set(),True,True),'completed')
        self.assertNotEqual(module.demo_outcome(20,records,{'vi-zh','zh-vi'},True,True),'completed')
        self.assertNotEqual(module.demo_outcome(1800,records,{'vi-zh','zh-vi'},False,True),'completed')
        records[0]['tts_backend']='wav_cache'
        self.assertNotEqual(module.demo_outcome(1800,records,{'vi-zh','zh-vi'},True,True),'completed')

    def test_launcher_rejects_shell_syntax_before_using_adb(self):
        script=ROOT/'campus_8550/Start-Campus.ps1'
        self.assertTrue(script.is_file(),'Single-entry campus launcher is missing')
        result=subprocess.run(['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File',str(script),
            '-Action','Prepare','-Serial','x;whoami'],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertIn('Invalid ADB serial',result.stderr)

    def test_native_profile_rejects_cpu_fallback_and_missing_runtime_evidence(self):
        path=ROOT/'campus_8550/native_benchmark.py'
        self.assertTrue(path.is_file(),'Native DSP evidence runner is missing')
        spec=importlib.util.spec_from_file_location('campus_native',path)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        dsp='Total Inference Time: 2400 us\nSubnet 0 (DSP) : 2300 us\n 0: fused : 2300 us : DSP\n'
        self.assertTrue(module.parse_profile(dsp)['exclusive_dsp_verified'])
        self.assertFalse(module.parse_profile(dsp+' 1: fallback : 10 us : CPU\n')['exclusive_dsp_verified'])
        self.assertFalse(module.parse_profile('Successfully executed graph')['exclusive_dsp_verified'])
        cycles='Total Inference Time: 45400 us\nSubnet 0 (DSP) : 36000 us\n 0: /conv:OpId_1 (cycles) : 126216 cycles : DSP\n 1: Output OpId_3 (cycles) : 9010 cycles : DSP\n'
        parsed=module.parse_profile(cycles)
        self.assertEqual(parsed['layer_count'],2)
        self.assertEqual(parsed['total_inference_us'],45400)
        self.assertTrue(parsed['exclusive_dsp_verified'])
        self.assertFalse(module.parse_profile(cycles+' 2: fallback : 12 cycles : CPU\n')['exclusive_dsp_verified'])
        self.assertFalse(module.parse_profile(cycles+' 2: fallback : 1e3 cycles : CPU\n')['exclusive_dsp_verified'])
        self.assertFalse(module.parse_profile(cycles+' 2: other : 12 ms : DSP\n')['exclusive_dsp_verified'])

    def test_live_summary_checks_raw_records_without_losing_monotonic_duration(self):
        from benchmarks.record_device_ux import summarize_session
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            records=[{'pair':pair,'input_type':'live_microphone','playback_started':True} for pair in ['vi-zh']*3+['zh-vi']*3]
            raw=json.dumps(records).encode('utf-8')
            (root/'microphone_records.json').write_bytes(raw)
            (root/'ux_summary.json').write_text(json.dumps({'scenario':'live','build':'fixture',
                'application_lifecycle':{'active_dialogue_s':1800},
                'evidence_source':{'microphone_records_file':'microphone_records.json',
                    'microphone_records_sha256':hashlib.sha256(raw).hexdigest()}}))
            (root/'ux_events.jsonl').write_text('\n'.join(json.dumps(r) for r in [
                {'event':'scenario_start','elapsed_s':1,'timestamp_local':'start'},
                {'event':'scenario_end','elapsed_s':1801,'timestamp_local':'end','outcome':'completed'}]))
            result=summarize_session(root)
            self.assertEqual(result['actual_duration_s'],1800)
            self.assertEqual(result.get('records_summary',{}).get('total_records'),6)
            (root/'microphone_records.json').write_bytes(b'[]')
            with self.assertRaises(ValueError):
                summarize_session(root)

    def test_network_monitor_io_error_cannot_reuse_an_earlier_offline_sample(self):
        module=self.module()
        monitor=module.NetworkMonitor(Path('unused.jsonl'),True)
        monitor.samples=1
        with patch.object(Path,'open',side_effect=OSError('disk full')):
            try:
                monitor._run()
            except OSError:
                self.fail('Network monitor must retain writer failure as failed verification')
        result=monitor.stop()
        self.assertFalse(result['all_observed_disconnected'])
        self.assertIn('disk full',result['monitor_error'])

    def test_collected_evidence_checksum_detects_changed_file(self):
        module=self.module()
        self.assertTrue(callable(getattr(module,'verify_checksums',None)),'Collected evidence verification missing')
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); (root/'raw.json').write_bytes(b'raw')
            (root/'checksums.sha256').write_text(hashlib.sha256(b'raw').hexdigest()+'  raw.json\n')
            self.assertEqual(module.verify_checksums(root),[])
            (root/'raw.json').write_bytes(b'changed')
            self.assertEqual(module.verify_checksums(root),['raw.json'])


if __name__=='__main__':
    unittest.main()
