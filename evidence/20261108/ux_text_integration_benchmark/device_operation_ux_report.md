# Device operation & UX (Text-driven Integration Test)

Text-driven integration benchmark; measures NMT inference and TTS compute from text inputs. Does not test physical microphone, live acoustic playback or live human interaction.

Scenario: Text-driven integration test of NMT and TTS (kiểm thử tích hợp NMT/TTS bằng văn bản, không phải microphone thực tế)
Build: HEAD 00258c70c64e39507c3abe8166caea6679942594
Status: completed
Actual duration (s): 47.70299999997951

- 2026-11-08T18:12:28.324200+07:00 scenario_start: 
- 2026-11-08T18:12:29.325545+07:00 note: OS: Windows-11-10.0.26300-SP0, CPU: Intel64 Family 6 Model 170 Stepping 4, mic: Microphone (AB13X USB Audio ID 1), speaker: Speakers (AB13X USB Audio ID 4), offline mode
- 2026-11-08T18:12:30.326241+07:00 control: start-gui
- 2026-11-08T18:13:00.122183+07:00 note: app-ready-ms=29796.0; PhoWhisper-small CT2, Whisper-small HF, NLLB-200, Piper TTS ready in memory
- 2026-11-08T18:13:01.625355+07:00 control: start-conversation
- 2026-11-08T18:13:04.796626+07:00 note: Text input provided (Vietnamese): Xin chào, tôi muốn hỏi đường đến sân bay. -> NMT translation: 你好,我想问你去机场的路线. (NMT+TTS compute: 1668.4 ms; không phải microphone/acoustic latency)
- 2026-11-08T18:13:07.788335+07:00 note: Text input provided (Chinese): 从这里直走然后向右转。 -> NMT translation: Tôi sẽ đi thẳng từ đây và quay về bên phải. (NMT+TTS compute: 991.1 ms; không phải microphone/acoustic latency)
- 2026-11-08T18:13:09.789577+07:00 control: pause-conversation
- 2026-11-08T18:13:11.315887+07:00 control: resume-conversation
- 2026-11-08T18:13:12.821322+07:00 recovery: Pipeline resumed smoothly; GUI controls responsive, speech translation loop intact
- 2026-11-08T18:13:13.823017+07:00 note: gui-log-saved: gui_session.json with 2 verified records
- 2026-11-08T18:13:14.823780+07:00 control: stop-gui
- 2026-11-08T18:13:16.023915+07:00 scenario_end: completed Text-driven integration test of NMT and TTS completed; verified model pipeline state transitions and speech synthesis execution
