"""Decode real AI Hub encoder outputs on the host to inspect task-level changes.

This hybrid diagnostic is not an on-device decoder or full-device E2E test.
It never changes the independently recorded numerical parity gate.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
import torch
from transformers.modeling_outputs import BaseModelOutput

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime.aihub_workflow import canonical_outputs, _data_hash
from runtime.artifacts import sha256_file
from config import HF_ASR_MODEL_ID, HF_NMT_MODEL_ID, FLORES_CODES


def decode(model, tokenizer, hidden, component, source_language='vi', attention_mask=None):
    hidden = np.asarray(hidden)
    if hidden.ndim != 3 or hidden.shape[0] != 1 or not np.isfinite(hidden).all():
        raise ValueError('Expected one finite encoder hidden-state tensor')
    kwargs = dict(encoder_outputs=BaseModelOutput(last_hidden_state=torch.from_numpy(hidden.copy()).float()),
                  do_sample=False, num_beams=1, max_new_tokens=128)
    if component == 'asr_encoder':
        kwargs.update(language=source_language, task='transcribe', return_timestamps=False,
                      return_dict_in_generate=True)
    elif component in {'nmt_encoder', 'nmt_encoder_body'}:
        if source_language not in {'vi', 'zh'} or attention_mask is None:
            raise ValueError('NMT requires source language and original attention mask')
        target = 'zh' if source_language == 'vi' else 'vi'
        kwargs.update(attention_mask=torch.from_numpy(attention_mask.copy()),
                      forced_bos_token_id=tokenizer.convert_tokens_to_ids(FLORES_CODES[target]))
    else:
        raise ValueError('Only ASR/NMT encoder diagnostics are supported')
    with torch.inference_mode():
        tokens = model.generate(**kwargs)
    if component == 'asr_encoder':
        tokens = tokens.sequences
    eos = model.generation_config.eos_token_id
    eos = eos if isinstance(eos, list) else [eos]
    return {'text': tokenizer.batch_decode(tokens, skip_special_tokens=True)[0].strip(),
            'tokens': tokens[0].tolist(), 'ended_with_eos': int(tokens[0, -1]) in eos}


def evaluate(run_directory, prepared_data):
    from transformers import AutoModelForSpeechSeq2Seq, AutoModelForSeq2SeqLM, AutoTokenizer
    torch.set_num_threads(2)
    run_directory, prepared_data = Path(run_directory), Path(prepared_data)
    manifest = json.loads((run_directory / 'manifest.json').read_text(encoding='utf-8'))
    metadata = json.loads((prepared_data / 'metadata.json').read_text(encoding='utf-8'))
    component = manifest['configuration']['component']
    if component not in {'asr_encoder', 'nmt_encoder', 'nmt_encoder_body'}:
        raise ValueError('Requires an ASR/NMT encoder run')
    if metadata['artifact_sha256'] != manifest['configuration']['artifact_sha256']:
        raise ValueError('Prepared tensors belong to a different encoder')
    if (metadata['component'] != component or
            metadata['evaluation_ids'] != manifest['data']['evaluation_ids']):
        raise ValueError('Evaluation IDs/component differ from the submitted run')
    recorded_provenance = manifest.get('data_provenance', {}).get('provenance', [])
    if metadata.get('provenance', []) != recorded_provenance:
        raise ValueError('Recorded text/audio provenance changed after cloud submission')
    if manifest['stages'].get('inference', {}).get('status') != 'SUCCESS':
        raise ValueError('Inference did not succeed; no semantic result can be claimed')
    count = metadata['eval_count']
    if count < 1 or len(metadata['evaluation_ids']) != count:
        raise ValueError('Invalid held-out sample count')
    with np.load(prepared_data / 'reference.npz', allow_pickle=False) as archive:
        reference = {name: [archive[f'{name}__{i}'].copy() for i in range(count)] for name in metadata['output_names']}
    with np.load(prepared_data / 'inputs.npz', allow_pickle=False) as archive:
        inputs = {name: [archive[f'eval_{i:03d}__{name}'].copy() for i in range(count)] for name in metadata['input_names']}
    if _data_hash(reference) != manifest['data']['reference_sha256'] or _data_hash(inputs) != manifest['data']['evaluation_sha256']:
        raise ValueError('Prepared references/inputs changed after cloud submission')
    output_path = run_directory / 'device_outputs.npz'
    with np.load(output_path, allow_pickle=False) as archive:
        names = list(dict.fromkeys(key.rsplit('__', 1)[0] for key in archive.files))
        actual = {name: [archive[f'{name}__{i}'].copy() for i in range(count)] for name in names}
    actual, mapping = canonical_outputs(actual, metadata['output_names'])
    if len(actual) != 1:
        raise ValueError('Expected exactly one encoder hidden-state output')
    hidden_name = metadata['output_names'][0]
    model_id = HF_ASR_MODEL_ID if component == 'asr_encoder' else HF_NMT_MODEL_ID
    loader = AutoModelForSpeechSeq2Seq if component == 'asr_encoder' else AutoModelForSeq2SeqLM
    model = loader.from_pretrained(model_id, local_files_only=True, low_cpu_mem_usage=True).eval()
    tokenizer = AutoTokenizer.from_pretrained(model_id, local_files_only=True)
    rows = []
    for index, identifier in enumerate(metadata['evaluation_ids']):
        language, sample_id = identifier.split('/', 1)
        mask = inputs['attention_mask'][index] if component.startswith('nmt_encoder') else None
        baseline = decode(model, tokenizer, reference[hidden_name][index], component, language, mask)
        device = decode(model, tokenizer, actual[hidden_name][index], component, language, mask)
        provenance = next((row for row in recorded_provenance if str(row['id']) == sample_id
                           and row['split'] == 'eval' and row.get('language', language) == language), {})
        row = {'id': identifier, 'recorded_source_text': provenance.get('text'),
               'ground_truth': provenance.get('reference_text'), 'cpu_encoder_host_decoder': baseline,
               'device_encoder_host_decoder': device, 'identical_tokens': baseline['tokens'] == device['tokens']}
        rows.append(row)
        print(f"{identifier}: identical_tokens={row['identical_tokens']}", flush=True)
    report = {'scope': 'cloud_encoder_plus_host_decoder_diagnostic', 'full_device_e2e': False,
              'decoder_device': 'local CPU', 'decoder_model': model_id,
              'decoder_revision': getattr(model.config, '_commit_hash', None),
              'inference_job': manifest['stages']['inference']['job_id'],
              'device_outputs_sha256': sha256_file(output_path), 'output_name_mapping': mapping,
              'samples': rows, 'identical_token_sequences': sum(row['identical_tokens'] for row in rows),
              'sample_count': count, 'all_generations_ended_with_eos': all(
                  row[key]['ended_with_eos'] for row in rows for key in ['cpu_encoder_host_decoder', 'device_encoder_host_decoder']),
              'quality_note': 'Inspect real texts; token agreement is not translation accuracy or a corpus-quality score.'}
    (run_directory / 'host_decoder_diagnostic.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-dir', type=Path, required=True)
    parser.add_argument('--data', type=Path, required=True)
    args = parser.parse_args()
    report = evaluate(args.run_dir, args.data)
    print(f"Host decoder diagnostic: {report['identical_token_sequences']}/{report['sample_count']} identical sequences")


if __name__ == '__main__':
    main()
