# 长沙方言词典 OCR 与 TTS 标注

本项目使用 PaddleOCR 提取长沙方言词典条目，并通过人工校对逐轮训练 IPA
识别模型。书页是最终依据；汉字优先使用原始中文 PaddleOCR，IPA 使用微调模型。

## 当前工作流

```text
changsha.pdf
  -> 提取页面
  -> 检测并裁剪词条
  -> 原始 PaddleOCR 识别汉字
  -> 微调模型识别 IPA
  -> 融合为粗标
  -> 8080 人工确认/跳过
  -> 生成训练集与验证集
  -> 多轮微调与评估
  -> 生成合法训练集与验证集
  -> 多轮微调与评估
```

## 当前数据状态

截至 2026-06-07：

- 第 1-30 页共检测并裁剪 `1684` 条。
- 已通过 `893` 条，已跳过 `88` 条，未处理 `703` 条。
- IPA 结构审计发现 `37` 条可疑标注，已从训练数据中排除。
- 当前合法训练数据 `856` 条，划分为训练集 `770` 条、验证集 `86` 条。
- 训练集和验证集均覆盖当前全部 IPA 模型字符。
- 尚未使用本次划分启动训练。

异常详情见 `results/annotation_audit_issues.csv`，划分详情见
`results/train_val_split_report.json`。

## 关键约定

- 汉字部分由原始中文 PaddleOCR 识别；微调模型主要负责 IPA。
- 已确认或已跳过的训练条目不得被批量粗标覆盖。
- 页眉、页脚、页码等无意义片段应跳过。
- 尖团音合并，平翘音合并。
- 鼻化元音在模型内部编码为单个码位，`ʰ` 保持独立。
- `ts` 后直接接数字时自动修正为 `tsɿ`。
- 人工校对服务使用 `8080`，由人工自行启动或重启。
- zi.tools 候选采用书本音系映射：不分尖团和平翘，按位置转换 `a`，
  `i + 鼻化元音` 统一为 `iɪ̃`，“子”的读音统一为 `0` 调。

## 目录结构

```text
changsha.pdf
configs/rec_changsha.yml
scripts/
  extract_pages.py
  detect_and_crop.py
  initial_ocr.py
  predict_base_chinese.py
  predict_batch.py
  fuse_hybrid_predictions.py
  merge_model_rough_labels.py
  auto_correct.py
  model_text_codec.py
  prepare_train_data.py
  build_dict.py
  train.py
  evaluate_model.py
  analyze_ipa_validation.py
  score_annotation_priority.py
  audit_annotations.py
  review_zi_server.py
  review_first5_server.py
data/
results/
output/
pretrain_models/
PaddleOCR/
```

## 环境

- Conda 环境：`paddle_gpu2`
- PaddlePaddle GPU 3.0.0
- PaddleOCR 2.7.3
- PyMuPDF

```powershell
conda activate paddle_gpu2
cd E:\changsha_tts
```

## 重建与粗标

```powershell
python scripts\extract_pages.py 1 30
python scripts\detect_and_crop.py 1 30
python scripts\initial_ocr.py 1 30
python scripts\predict_base_chinese.py 1 30
python scripts\predict_batch.py
python scripts\fuse_hybrid_predictions.py
python scripts\auto_correct.py
python scripts\score_annotation_priority.py
```

## 校对

```powershell
python scripts\fetch_zitools_candidates.py
python scripts\review_zi_server.py
```

打开 `http://localhost:8080`。`review_zi_server.py` 是当前训练标注页面：
每条一个编辑框，提供 zi.tools 自动候选、IPA 输入按钮，并清楚标注未处理、
已通过和已跳过状态。

独立的最终三栏词典校对页面仍保留在 `review_first5_server.py`。

## 审计与划分

```powershell
python scripts\audit_annotations.py
python scripts\prepare_train_data.py
```

审计器检查非法韵母、声调、无法解析内容和缺失 IPA。划分脚本只使用结构合法的
已通过条目，并确保训练集与验证集覆盖全部当前 IPA 模型字符。

## 训练

```powershell
python scripts\prepare_train_data.py
python scripts\build_dict.py
python scripts\train.py
python scripts\evaluate_model.py
python scripts\analyze_ipa_validation.py
```

默认训练配置位于 `configs/rec_changsha.yml`。模型输出位于
`output/rec_changsha/`。

## 数据恢复说明

项目于 2026-06-07 因格式化丢失后，根据 Claude 文件历史和 Codex 会话日志重建。
原始 PDF、前 30 页裁剪和后续人工标注均已重新建立；旧 40 轮模型权重未恢复。
恢复工具位于 `tools/recover_from_logs.py`。
