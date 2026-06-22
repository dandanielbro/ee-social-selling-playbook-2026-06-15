# EE 商業拆解逐字稿站

這個專案是從 UBO / 一燈總站獨立出來的單場逐字稿網站，收錄：

- `index.html`：整理版首頁
- `transcript/index.html`：完整逐字稿
- `scripts/build_site.py`：從本機轉錄 JSON 重建頁面

## 來源

- 音檔：`/Users/dan/Downloads/2026-06-15_乾媽醫美分析.wav`
- 轉錄 JSON：`output/ubo-ee-medical-aesthetics-2026-06-15/2026-06-15_乾媽醫美分析.json`

## 重建

```bash
python3 scripts/build_site.py
```

## 備註

- 已排除開場 `00:03:20` 到 `00:04:57` 的明顯 Whisper 幻聽雜訊。
- 尚未做 speaker diarization，逐字稿目前以 `EE（主講）` 為保守主標示。
