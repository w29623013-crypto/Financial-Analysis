# 多公司財報研究工具

本專案依「股票代號＋公司名稱」分資料夾保存。每份來源、報告與 Excel 檔名都帶有股票代號與公司名稱，從檔案總管即可辨識。

## 最快入口

日常使用請直接打開專案第一層的 `財報中心/`：

```text
財報中心/
├─ 00_使用說明.md
├─ 2415_錩新/
│  ├─ 2415_錩新_財報分析報告.md
│  ├─ 2415_錩新_財報研究明細.xlsx
│  ├─ 2415_錩新_手機下載包.zip
│  └─ 原始財報/
└─ 3706_神達/
   ├─ 3706_神達_財報分析報告.md
   ├─ 3706_神達_財報研究明細.xlsx
   ├─ 3706_神達_手機下載包.zip
   └─ 原始財報/
```

`companies/` 是程式與可追溯資料的內部結構，不需要從那裡尋找日常交付檔案。

## 公司資料夾

```text
companies/
├─ 2415_錩新/
│  ├─ source_pdfs/                         # 原始合併財報 PDF
│  ├─ data/                                # 抽取資料、官方市場資料與模型輸出
│  ├─ reports/2415_錩新_財報分析報告.md
│  └─ outputs/2415_錩新_財報研究明細.xlsx
└─ 3706_神達/
   ├─ source_pdfs/                         # 原始合併財報 PDF
   ├─ data/                                # 抽取資料、官方市場資料與模型輸出
   ├─ reports/3706_神達_財報分析報告.md
   └─ outputs/3706_神達_財報研究明細.xlsx
```

`AI1` 代表 IFRSs 合併財務報告。本工具不把 `AI3` 個體財報混入合併報表模型。

## 一鍵重新執行

「一鍵重新執行」是指：用公司資料夾內已保存的原始 PDF 與市場資料，依序重新抽取、計算、執行測試、產生 Markdown、產生 Excel，最後掃描 Excel 公式錯誤。它不會猜補缺漏資料，也不等於自動下載最新財報或行情。

重建完成後會同步更新 `財報中心/股票代號_公司名稱/` 與該公司的手機下載 ZIP。

重建錩新：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\run_research.ps1 -StockCode 2415
```

重建神達：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\run_research.ps1 -StockCode 3706
```

若 PDF 已抽取完成、只想快速重算模型與輸出：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\run_research.ps1 -StockCode 3706 -SkipExtraction
```

## 研究範圍

- 近五年營收成長率、毛利率、營業利益率
- 營業 ROIC、自由現金流、淨負債、現金轉換率
- 財務改善比較
- 歷史 P/E、P/B 與殖利率區間
- DCF、反向 DCF、情境分析、敏感度分析
- 同業估值比較
- 跨公司通用財務分級與一句話診斷
- DCF／SOTP／相對估值的適用性判斷
- 缺漏資料清單；未取得的月營收、營運資金天數與市場強度不會猜測

每筆財務數字保存原始來源、期間、單位與公式；缺漏值維持缺漏並說明限制。

## 共用資料契約

所有公司在產出報告前，都必須通過同一套阻擋式驗證：來源檔案與 SHA-256、PDF 頁碼、公司與股票代號、報表口徑、期間、幣別、單位、缺值原因、行情時效，以及主要財務公式重算。任何一項失敗，流程會停止，不會生成看似完整但不可追溯的報告。

- `config/financial_rules.json`：共用資料規則、時效與診斷門檻。
- `config/companies.json`：股票代號對應的公司資料夾與產出流程。
- `src/data_contract.py`：實際執行資料契約與公式驗證。

新增公司時，先建立公司資料夾與來源映射，再把執行項目登錄到 `config/companies.json`；不必再修改一鍵執行腳本中的股票代號判斷。公司特有的科目映射仍須逐家公司確認，系統不會自行猜測。
