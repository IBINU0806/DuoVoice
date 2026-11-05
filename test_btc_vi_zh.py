import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
from nmt.nllb import NLLBTranslator
from dataset_loader import btc_data

def main():
    translator = NLLBTranslator()

    samples_vi_zh = btc_data.load_samples('vi-zh')[:5]
    print("=== Testing VI -> ZH (Vietnamese to Chinese) ===")
    for s in samples_vi_zh:
        pred = translator.translate(s['source'], src_lang='vi', tgt_lang='zh')
        print(f"ID: {s['id']}")
        print(f"  VI Input:  {s['source']}")
        print(f"  ZH Target: {s['target']}")
        print(f"  ZH Pred:   {pred}")

    samples_zh_vi = btc_data.load_samples('zh-vi')[:5]
    print("\n=== Testing ZH -> VI (Chinese to Vietnamese) ===")
    for s in samples_zh_vi:
        pred = translator.translate(s['source'], src_lang='zh', tgt_lang='vi')
        print(f"ID: {s['id']}")
        print(f"  ZH Input:  {s['source']}")
        print(f"  VI Target: {s['target']}")
        print(f"  VI Pred:   {pred}")

if __name__ == "__main__":
    main()
