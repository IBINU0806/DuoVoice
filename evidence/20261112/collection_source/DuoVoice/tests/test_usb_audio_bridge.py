"""USB audio transport must reject truncated or invalid microphone payloads."""
import importlib.util
from pathlib import Path
import socket
import struct
import subprocess
import sys
import unittest
import tempfile
from types import SimpleNamespace
from unittest.mock import patch, Mock


class USBBridgeTests(unittest.TestCase):
    @unittest.skipUnless(sys.platform == 'win32', 'Windows launcher')
    def test_launcher_rejects_remote_shell_syntax_before_connecting(self):
        script = Path(__file__).resolve().parents[2]/'Start-Laptop-Audio.ps1'
        self.assertTrue(script.is_file(), 'Standalone laptop audio launcher missing')
        result = subprocess.run(['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File',str(script),
            '-RemoteDirectory','/data/x;whoami'],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertIn('Invalid remote directory',result.stderr)

    def module(self):
        path = Path(__file__).resolve().parents[1] / 'campus_8550/usb_audio_bridge.py'
        self.assertTrue(path.is_file(), 'USB audio bridge is missing')
        spec = importlib.util.spec_from_file_location('usb_bridge_test', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_packet_round_trip_preserves_unicode_and_binary(self):
        bridge = self.module()
        a, b = socket.socketpair()
        try:
            bridge.send_packet(a, {'text': 'Xin chào 你好'}, b'\x00\xff\x01')
            header, payload = bridge.recv_packet(b)
            self.assertEqual(header['text'], 'Xin chào 你好')
            self.assertEqual(payload, b'\x00\xff\x01')
        finally:
            a.close(); b.close()

    def test_truncation_and_oversized_header_fail_without_waiting_for_payload(self):
        bridge = self.module()
        for raw, error in [(struct.pack('!I', 65537), ValueError),
                           (struct.pack('!I', 20) + b'{}', ConnectionError)]:
            a, b = socket.socketpair()
            try:
                a.sendall(raw); a.shutdown(socket.SHUT_WR)
                with self.assertRaises(error): bridge.recv_packet(b)
            finally:
                a.close(); b.close()

    def test_microphone_validation_rejects_rate_length_and_nonfinite_audio(self):
        bridge = self.module()
        header = {'type': 'utterance', 'turn': 1, 'sample_rate': 16000}
        audio = struct.pack('<8000f', *([0.02] * 8000))
        bridge.validate_audio(header, audio)
        for h, payload in [({**header, 'sample_rate': 44100}, audio),
                           (header, b'bad'), (header, b''),
                           (header, struct.pack('<f', float('nan')) * 8000)]:
            with self.assertRaises(ValueError): bridge.validate_audio(h, payload)

    def test_playback_uses_headset_native_rate(self):
        import numpy as np
        bridge = self.module()
        self.assertTrue(callable(getattr(bridge, 'play_laptop_audio', None)))
        sd = SimpleNamespace(query_devices=Mock(return_value={'default_samplerate': 48000}),
                             check_output_settings=Mock(), play=Mock())
        with patch('sounddevice.query_devices', sd.query_devices), patch('sounddevice.check_output_settings', sd.check_output_settings), patch('sounddevice.play', sd.play):
            bridge.play_laptop_audio(np.full(2400, 0.1, np.float32), 24000, 12)
        args, kwargs = sd.play.call_args
        self.assertEqual(args[1], 48000)
        self.assertEqual(len(args[0]), 4800)
        self.assertEqual(kwargs['device'], 12)

    def test_disconnect_keeps_session_metadata(self):
        bridge = self.module()
        sd = SimpleNamespace(query_devices=lambda *a: {'name': 'fixture', 'default_samplerate':48000,
                                                      'max_input_channels':2})
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)/'new'
            with patch('sounddevice.query_devices', sd.query_devices), patch.object(socket,'create_connection',side_effect=OSError('USB disconnected')):
                with self.assertRaises(OSError):
                    bridge.client(SimpleNamespace(output=output,mic=15,speaker=12,port=28855))
            self.assertTrue((output/'session.json').is_file(), 'Disconnected session lost its device evidence')


if __name__ == '__main__': unittest.main()
