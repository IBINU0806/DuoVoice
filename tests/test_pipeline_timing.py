"""Trace boundaries exercise real orchestration, isolating only model/device I/O."""
import time
import unittest
from unittest.mock import patch

import numpy as np

from pipeline import OneVoicePipeline, Utterance
from audio.playback import PlaybackTicket


class PipelineTimingTests(unittest.TestCase):
    def test_tts_end_follows_assembly_of_all_chunks(self):
        pipeline = OneVoicePipeline(prewarm=False, playback_enabled=False)
        pipeline.tts.tts.cache_enabled = False
        events = []
        pipeline.on_trace = events.append
        concatenate = np.concatenate
        assembled = []
        def assemble(chunks, *args, **kwargs):
            self.assertNotIn('tts_end', [e['event'] for e in events])
            assembled.append(True)
            return concatenate(chunks, *args, **kwargs)
        with patch.object(pipeline.tts.tts, '_piper', return_value=np.ones(240, np.float32)*.1), patch(
            'pipeline.np.concatenate', side_effect=assemble
        ):
            pipeline.synthesize_speech('您好,今天检查设备。', 'zh')
        self.assertTrue(assembled)
        self.assertEqual(events[-1]['event'], 'tts_end')

    def test_job_invalidated_during_asr_has_a_terminal_cancel_marker(self):
        pipeline = OneVoicePipeline(prewarm=False, playback_enabled=False)
        events = []
        pipeline.on_trace = events.append
        pipeline._ready_event.set()
        pipeline.set_auto_detect_language(False)
        def decode(*args, **kwargs):
            pipeline.interrupt_playback()
            return 'xin chào'
        with patch.object(pipeline, 'transcribe_audio', side_effect=decode):
            pipeline.start_pipeline()
            try:
                pipeline.submit_utterance(np.ones(480, np.float32))
                deadline = time.monotonic()+2
                while pipeline.utterance_queue.unfinished_tasks and time.monotonic()<deadline:
                    time.sleep(.01)
                self.assertIn('inference_cancelled', [e['event'] for e in events])
                self.assertEqual(pipeline.results, [])
            finally:
                pipeline.close()

    def test_stage_markers_enclose_model_calls_and_waveforms_keep_their_job(self):
        pipeline = OneVoicePipeline(prewarm=False, playback_enabled=False)
        events = []
        pipeline.on_trace = events.append
        waveform = np.ones(240, np.float32) * .1

        def model(event_start, event_end, output):
            def call(*args, **kwargs):
                self.assertTrue(events, 'Model called without a start trace')
                self.assertEqual(events[-1]['event'], event_start)
                time.sleep(.003)
                self.assertNotIn(event_end, [e['event'] for e in events if e.get('job_key') == current_key[0]])
                return output
            return call

        current_key = [None]
        saved = []
        def trace(event):
            events.append(event)
            current_key[0] = event.get('job_key')
            if event['event'] == 'waveform_ready':
                saved.append((event['job_key'], event['audio'], event['record']['translation']))
        pipeline.on_trace = trace
        with patch.object(pipeline, 'transcribe_audio', side_effect=model('asr_start', 'asr_end', 'xin chào')), patch.object(
            pipeline.nmt, 'translate', side_effect=model('translation_start', 'translation_end', '您好')
        ), patch.object(pipeline.tts, 'synthesize_stream', side_effect=model('tts_chunk_start', 'tts_chunk_end', waveform)):
            for index in range(2):
                now = time.monotonic()
                job = Utterance(waveform, ('vi', 'zh'), 0, 0, now-.1, now)
                # Keep the previous trace group distinct even if Python reuses object ids.
                pipeline._translate_utterance(job)
        self.assertEqual(len(saved), 2)
        self.assertNotEqual(saved[0][0], saved[1][0])
        np.testing.assert_array_equal(saved[0][1], waveform)
        for key, _, _ in saved:
            group = {e['event']: e for e in events if e.get('job_key') == key}
            for start, end in [('asr_start','asr_end'), ('translation_start','translation_end'), ('tts_start','tts_end')]:
                self.assertGreater(group[end]['perf_counter_ns']-group[start]['perf_counter_ns'], 2_000_000)
            self.assertLess(group['tts_chunk_end']['perf_counter_ns'], group['waveform_ready']['perf_counter_ns'])

    def test_rejected_jobs_have_a_terminal_trace(self):
        pipeline = OneVoicePipeline(prewarm=False, playback_enabled=False)
        events = []
        pipeline.on_trace = events.append
        pipeline.is_running = True
        try:
            for _ in range(pipeline.utterance_queue.maxsize):
                self.assertTrue(pipeline.submit_utterance(np.ones(240, np.float32)))
            self.assertFalse(pipeline.submit_utterance(np.ones(240, np.float32)))
            self.assertTrue(events, 'Rejected input has no terminal trace')
            self.assertEqual(events[-1]['event'], 'utterance_rejected')
            self.assertEqual(events[-2]['event'], 'utterance_submit')
            self.assertEqual(events[-1]['job_key'], events[-2]['job_key'])
        finally:
            pipeline.close()

    def test_playback_trace_preserves_driver_estimate_separately_from_callback_time(self):
        pipeline = OneVoicePipeline(prewarm=False)
        events = []
        pipeline.on_trace = events.append
        waveform = np.ones(240, np.float32)*.1
        now = time.monotonic()
        job = Utterance(waveform, ('vi','zh'), 0,0,now-.2,now)
        record = {'playback_started': False}
        estimate = now+.1
        ticket = PlaybackTicket()
        def device(*args, on_started, **kwargs):
            on_started(estimate)
            ticket.started.set()
            ticket.done.set()
            return ticket
        with patch.object(pipeline.playback, 'play', side_effect=device):
            pipeline._play_audio(waveform, record=record, job=job)
        self.assertIn('playback_start', [e['event'] for e in events])
        started = next(e for e in events if e['event']=='playback_start')
        self.assertEqual(started['driver_estimated_start_monotonic_s'], estimate)
        self.assertAlmostEqual(record['speech_end_to_playback_ms'], 300, places=3)
        self.assertIs(next(e for e in events if e['event']=='playback_queued')['ticket'], ticket)


if __name__ == '__main__':
    unittest.main()
