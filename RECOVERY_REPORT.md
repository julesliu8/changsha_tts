# Recovery Report

Recovered on 2026-06-07 from Claude file history, Codex session logs, and the
original PDF copy stored by WeChat.

## Restored

- Original `changsha.pdf`
- 30 rendered page images
- 1684 ordered crops for pages 1-30
- `data/detection_results.json`
- Original PaddleOCR rough labels in `results/initial_ocr_results.json`
- OCR, correction, hybrid prediction, training, evaluation, priority scoring,
  and review scripts
- Final 8080 review UI with page ordering, three fields, confirm/skip state,
  and CSV export

## Not Recoverable From Logs

- The complete set of 860 human-verified labels
- The 40-epoch fine-tuned model parameters
- The old PaddleOCR Git checkout
- Downloaded training-model parameters

All 1684 final-review entries are intentionally initialized as unconfirmed.
Historical labels were not silently replaced with model predictions.

## Required Before Training

```powershell
git clone --branch release/2.7 https://github.com/PaddlePaddle/PaddleOCR.git PaddleOCR
python scripts\download_model.py
```

Then collect verified labels and run:

```powershell
python scripts\prepare_train_data.py
python scripts\build_dict.py
python scripts\train.py
```
