import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const companyDir = path.join(root, "companies", "3706_神達");
const inputPath = path.join(
  companyDir,
  "data",
  "output",
  "3706_神達_integrated_analysis.json",
);
const outputDir = path.join(companyDir, "outputs");
const previewDir = path.join(root, "tmp", "xlsx-3706", "previews");
const outputPath = path.join(outputDir, "3706_神達_財報研究明細.xlsx");
const data = JSON.parse(await fs.readFile(inputPath, "utf8"));

const workbook = Workbook.create();
const cover = workbook.worksheets.add("Cover");
const diagnosticsSheet = workbook.worksheets.add("Diagnostics");
const financials = workbook.worksheets.add("Financials");
const balance = workbook.worksheets.add("Balance");
const assumptions = workbook.worksheets.add("Assumptions");
const dcf = workbook.worksheets.add("DCF");
const reverseDcf = workbook.worksheets.add("Reverse_DCF");
const scenarios = workbook.worksheets.add("Scenarios");
const sensitivity = workbook.worksheets.add("Sensitivity");
const history = workbook.worksheets.add("Historical_Valuation");
const peers = workbook.worksheets.add("Peer_Comps");
const sources = workbook.worksheets.add("Sources");
const checks = workbook.worksheets.add("Checks");
workbook.comments.setSelf({ displayName: "User" });

const colors = {
  navy: "#17365D",
  teal: "#0F6B78",
  lightBlue: "#DDEBF7",
  lightGray: "#F2F2F2",
  midGray: "#D9E1F2",
  white: "#FFFFFF",
  black: "#000000",
  green: "#008000",
  inputBlue: "#0000FF",
  red: "#C00000",
  paleGreen: "#E2F0D9",
  paleRed: "#FCE4D6",
  paleYellow: "#FFF2CC",
};
const amountFmt = '#,##0;[Red](#,##0);-';
const currencyFmt = '"NT$"#,##0.00;[Red]("NT$"#,##0.00);-';
const perShareFmt = '"NT$"0.00;[Red]("NT$"0.00);-';
const percentFmt = '0.0%;[Red](0.0%);-';
const multipleFmt = '0.0x;[Red](0.0x);-';

function title(sheet, address, text) {
  const range = sheet.getRange(address);
  range.merge();
  range.values = [[text]];
  range.format = {
    fill: colors.navy,
    font: { bold: true, color: colors.white, size: 16 },
    horizontalAlignment: "left",
    verticalAlignment: "center",
  };
  range.format.rowHeight = 28;
}

function section(sheet, address, text) {
  const range = sheet.getRange(address);
  range.merge();
  range.values = [[text]];
  range.format = {
    fill: colors.navy,
    font: { bold: true, color: colors.white },
    horizontalAlignment: "left",
  };
}

function header(range) {
  range.format = {
    fill: colors.teal,
    font: { bold: true, color: colors.white },
    horizontalAlignment: "center",
    verticalAlignment: "center",
    wrapText: true,
    borders: { preset: "outside", style: "thin", color: colors.navy },
  };
}

function total(range) {
  range.format = {
    font: { bold: true },
    borders: { top: { style: "thin", color: colors.navy } },
  };
}

function colLetter(index) {
  let result = "";
  let n = index;
  while (n > 0) {
    n -= 1;
    result = String.fromCharCode(65 + (n % 26)) + result;
    n = Math.floor(n / 26);
  }
  return result;
}

function sourceRecord(period, metric) {
  return data.source_records.find(
    (row) => row.period === period && row.metric_key === metric,
  );
}

function addSourceComment(sheet, address, row) {
  if (!row) return;
  workbook.comments.addThread(
    { cell: sheet.getRange(address) },
    `Source: ${row.source_file} | Page: ${row.pdf_page} | Period: ${row.period} | ` +
      `Unit: ${row.currency} ${row.unit} | Scope: ${row.scope} | Code: ${row.line_code} | ` +
      `Method: ${row.extraction_method} | SHA-256: ${row.source_sha256}` +
      (row.formula ? ` | Formula: ${row.formula}` : ""),
  );
}

for (const sheet of [
  cover,
  diagnosticsSheet,
  financials,
  balance,
  assumptions,
  dcf,
  reverseDcf,
  scenarios,
  sensitivity,
  history,
  peers,
  sources,
  checks,
]) {
  sheet.showGridLines = false;
}

// Cover
title(cover, "A1:J2", "神達（3706）財報、估值與情境研究工具");
cover.getRange("A4:B9").values = [
  ["分析日期", data.metadata.analysis_date],
  ["市場資料日", data.metadata.market_data_as_of],
  ["報表口徑", "僅合併財務報表"],
  ["市場收盤價", data.market.closing_price],
  ["模型狀態", null],
  ["模型單位", "TWD 仟元；每股數值為 TWD"],
];
cover.getRange("A4:A9").format = {
  fill: colors.lightBlue,
  font: { bold: true },
};
cover.getRange("B7").format.numberFormat = perShareFmt;
cover.getRange("B8").formulas = [["='Checks'!B17"]];
cover.getRange("B8").format.font = { bold: true };
cover.getRange("A4:B9").format.borders = {
  preset: "outside",
  style: "thin",
  color: colors.midGray,
};

section(cover, "A11:B11", "財務是否變好？");
cover.getRange("A12:B18").values = [
  ["2021-2025 營收 CAGR", null],
  ["毛利率變化", null],
  ["營業利益率變化", null],
  ["ROIC 變化", null],
  ["營運資金前 FCFF 變化", null],
  ["嚴格淨負債變化", null],
  ["結論", data.improvement_summary.conclusion],
];
cover.getRange("B12:B17").formulas = [
  ["=('Financials'!F4/'Financials'!B4)^(1/4)-1"],
  ["='Financials'!F6-'Financials'!B6"],
  ["='Financials'!F7-'Financials'!B7"],
  ["='Financials'!F17-'Financials'!B17"],
  ["='Financials'!F15-'Financials'!B15"],
  ["='Balance'!G14-'Balance'!C14"],
];
cover.getRange("B12:B15").format.numberFormat = percentFmt;
cover.getRange("B16:B17").format.numberFormat = amountFmt;
cover.getRange("B18").format.wrapText = true;
cover.getRange("A12:A18").format = {
  fill: colors.lightGray,
  font: { bold: true },
};

section(cover, "D11:E11", "估值摘要");
cover.getRange("D12:E18").values = [
  ["Bear：100%帳面資產橋接", null],
  ["Base：100%帳面資產橋接", null],
  ["Bull：100%帳面資產橋接", null],
  ["目前股價", data.market.closing_price],
  ["營運價值：僅嚴格淨負債", null],
  ["同業中位數 P/E 隱含價", null],
  ["估值解讀", "Base 不是完成的 SOTP；86.38 元使用100%帳面非營運資產橋接，營運價值僅作下限敏感度。"],
];
cover.getRange("E12:E14").formulas = [
  ["='Scenarios'!B26"],
  ["='Scenarios'!C26"],
  ["='Scenarios'!D26"],
];
cover.getRange("E16:E17").formulas = [
  ["=('DCF'!B25-'Balance'!H14)/'Assumptions'!B7"],
  ["='Peer_Comps'!G10"],
];
cover.getRange("E12:E17").format.numberFormat = perShareFmt;
cover.getRange("E18").format.wrapText = true;
cover.getRange("D12:D18").format = {
  fill: colors.lightGray,
  font: { bold: true },
};

section(cover, "A21:J21", "重要限制");
cover.getRange("A22:J25").merge();
cover.getRange("A22").values = [[data.dcf.limitations.join(" ")]];
cover.getRange("A22:J25").format = {
  fill: colors.paleYellow,
  wrapText: true,
  verticalAlignment: "top",
  borders: { preset: "outside", style: "thin", color: "#BF9000" },
};

cover.getRange("A1:J25").format.font.name = "Microsoft JhengHei";
cover.getRange("A:A").format.columnWidth = 24;
cover.getRange("B:B").format.columnWidth = 42;
cover.getRange("C:C").format.columnWidth = 3;
cover.getRange("D:D").format.columnWidth = 24;
cover.getRange("E:E").format.columnWidth = 42;
cover.getRange("F:J").format.columnWidth = 12;
cover.freezePanes.freezeRows(2);

// Generic diagnostics
const diagnostics = data.generic_diagnostics;
title(diagnosticsSheet, "A1:H2", "通用財務診斷與估值方法適用性");
diagnosticsSheet.getRange("A4:D4").values = [[
  "模組",
  "指標",
  "數值／狀態",
  "判斷或說明",
]];
header(diagnosticsSheet.getRange("A4:D4"));
diagnosticsSheet.getRange("A5:D20").values = [
  ["總覽", "綜合分級", diagnostics.overall_grade, diagnostics.overall_state],
  ["總覽", "一句話診斷", null, diagnostics.one_sentence_diagnosis],
  ["營收", "最新年度成長率", diagnostics.revenue.latest_annual_growth, "Revenue_t / Revenue_(t-1) - 1"],
  ["營收", "年度成長加速度", diagnostics.revenue.annual_acceleration, "本期營收年增率 - 前期營收年增率"],
  ["營收", "最新季度成長率", diagnostics.revenue.latest_quarter_growth, diagnostics.revenue.latest_quarter_period],
  ["獲利", "獲利品質狀態", diagnostics.profitability.state, "營業利益增速與營收增速交叉判斷"],
  ["獲利", "營業利益增速－營收增速", diagnostics.profitability.operating_profit_growth_minus_revenue_growth, "正值代表營運槓桿改善"],
  ["獲利", "最新季度營業利益率變化", diagnostics.profitability.latest_quarter_margin_change, "最新季度與可比季度差"],
  ["現金流", "最新 FCF", diagnostics.cash_flow.latest_fcf, "CFO - Capex"],
  ["現金流", "三年平均現金轉換率", diagnostics.cash_flow.three_year_average_cash_conversion, "三年平均 CFO / Net income"],
  ["現金流", "近三年 FCF 正數年數", diagnostics.cash_flow.positive_fcf_years_last_three, "0 至 3 年"],
  ["負債", "嚴格淨負債變化", diagnostics.leverage.strict_net_debt_change, "最新期 - 前一期"],
  ["資本效率", "ROIC－WACC", diagnostics.capital_efficiency.roic_minus_wacc, "正值代表創造經濟價值"],
  ["估值適用性", "建議主方法", diagnostics.valuation_suitability.primary_method, diagnostics.valuation_suitability.reason],
  ["估值適用性", "DCF 適用度", diagnostics.valuation_suitability.dcf_suitability, "高／中／低"],
  ["轉型", "驗證階段", diagnostics.transformation_stage, "營收、獲利、現金流交叉判斷"],
];
diagnosticsSheet.getRange("C7:C9").format.numberFormat = percentFmt;
diagnosticsSheet.getRange("C11:C12").format.numberFormat = percentFmt;
diagnosticsSheet.getRange("C13").format.numberFormat = amountFmt;
diagnosticsSheet.getRange("C14").format.numberFormat = percentFmt;
diagnosticsSheet.getRange("C16").format.numberFormat = amountFmt;
diagnosticsSheet.getRange("C17").format.numberFormat = percentFmt;
diagnosticsSheet.getRange("A5:A20").format = {
  fill: colors.lightBlue,
  font: { bold: true },
};
diagnosticsSheet.getRange("D5:D20").format.wrapText = true;
section(diagnosticsSheet, "A22:H22", "尚未取得，因此不猜測");
diagnosticsSheet.getRange("A23:H26").merge();
diagnosticsSheet.getRange("A23").values = [[
  diagnostics.unavailable_without_additional_sources.join("、"),
]];
diagnosticsSheet.getRange("A23:H26").format = {
  fill: colors.paleYellow,
  wrapText: true,
  verticalAlignment: "top",
  borders: { preset: "outside", style: "thin", color: "#BF9000" },
};
diagnosticsSheet.getRange("A:A").format.columnWidth = 18;
diagnosticsSheet.getRange("B:B").format.columnWidth = 30;
diagnosticsSheet.getRange("C:C").format.columnWidth = 30;
diagnosticsSheet.getRange("D:D").format.columnWidth = 64;
diagnosticsSheet.getRange("E:H").format.columnWidth = 12;
diagnosticsSheet.getRange("A1:H26").format.font.name = "Microsoft JhengHei";
diagnosticsSheet.freezePanes.freezeRows(4);

// Financials
title(financials, "A1:M2", "五年合併財務趨勢（所有衍生數值皆為 Excel 公式）");
const annualPeriods = data.annual_metrics.map((row) => row.period);
financials.getRange("A3:G3").values = [[
  "指標",
  ...annualPeriods,
  "公式／說明",
]];
header(financials.getRange("A3:G3"));
const finLabels = [
  "營收",
  "營收成長率",
  "毛利率",
  "營業利益率",
  "有效稅率",
  "NOPAT",
  "折舊及攤銷",
  "資本支出",
  "營業活動現金流",
  "報表口徑自由現金流",
  "營運資金前 FCFF 調整",
  "營運資金前 FCFF 診斷值",
  "現金轉換率",
  "ROIC",
];
financials.getRange("A4:A17").values = finLabels.map((x) => [x]);
financials.getRange("G4:G17").values = [
  ["合併營收"],
  ["Revenue_t / Revenue_(t-1) - 1"],
  ["Gross profit / Revenue"],
  ["Operating profit / Revenue"],
  ["Income tax expense / Pretax profit"],
  ["Operating profit × (1 - Effective tax rate)"],
  ["Depreciation + Amortization"],
  ["-(PP&E purchase cash flow + Intangible purchase cash flow)"],
  ["合併現金流量表"],
  ["Operating cash flow - Capex"],
  ["此診斷列固定為零；報表 FCF 仍使用實際 OCF"],
  ["NOPAT + D&A - Capex（未扣營運資金）"],
  ["Operating cash flow / Net income"],
  ["NOPAT / Average invested capital"],
];

for (let i = 0; i < annualPeriods.length; i += 1) {
  const col = colLetter(i + 2);
  const period = annualPeriods[i];
  const row = data.annual_metrics[i];
  financials.getRange(`${col}4`).values = [[row.revenue]];
  financials.getRange(`${col}5`).formulas = [[
    i === 0 ? "" : `=${col}4/${colLetter(i + 1)}4-1`,
  ]];
  financials.getRange(`${col}6`).formulas = [[
    `=${row.gross_profit}/${col}4`,
  ]];
  financials.getRange(`${col}7`).formulas = [[
    `=${row.operating_profit}/${col}4`,
  ]];
  financials.getRange(`${col}8`).formulas = [[
    `=${row.income_tax_expense}/${row.pretax_profit}`,
  ]];
  financials.getRange(`${col}9`).formulas = [[
    `=${row.operating_profit}*(1-${col}8)`,
  ]];
  financials.getRange(`${col}10`).formulas = [[
    `=${row.depreciation}+${row.amortization}`,
  ]];
  financials.getRange(`${col}11`).formulas = [[
    `=-(${row.capex_ppe_cashflow}+${row.capex_intangible_cashflow})`,
  ]];
  financials.getRange(`${col}12`).values = [[row.operating_cash_flow]];
  financials.getRange(`${col}13`).formulas = [[`=${col}12-${col}11`]];
  financials.getRange(`${col}14`).values = [[row.core_nwc_change_proxy]];
  financials.getRange(`${col}15`).formulas = [[
    `=${col}9+${col}10-${col}11-${col}14`,
  ]];
  financials.getRange(`${col}16`).formulas = [[
    `=${col}12/${row.net_income}`,
  ]];
  financials.getRange(`${col}17`).formulas = [[
    `=${col}9/AVERAGE('Balance'!${col}17,'Balance'!${colLetter(i + 3)}17)`,
  ]];

  for (const metric of [
    "revenue",
    "operating_cash_flow",
    "core_nwc_change_proxy",
  ]) {
    const rowMap = {
      revenue: 4,
      operating_cash_flow: 12,
      core_nwc_change_proxy: 14,
    };
    addSourceComment(
      financials,
      `${col}${rowMap[metric]}`,
      sourceRecord(period, metric),
    );
  }
}

financials.getRange("B4:F4").format.numberFormat = amountFmt;
financials.getRange("B5:F8").format.numberFormat = percentFmt;
financials.getRange("B9:F15").format.numberFormat = amountFmt;
financials.getRange("B16:F17").format.numberFormat = percentFmt;
financials.getRange("B4:F17").format.font.color = colors.black;
financials.getRange("B4:F4").format.font.color = colors.green;
financials.getRange("B12:F12").format.font.color = colors.green;
financials.getRange("B14:F14").format.font.color = colors.green;
total(financials.getRange("A13:F13"));
total(financials.getRange("A15:F15"));
total(financials.getRange("A17:F17"));

section(financials, "A20:G20", "最新季度比較");
financials.getRange("A21:D21").values = [[
  "指標",
  "2025 Q1",
  "2026 Q1",
  "公式／說明",
]];
header(financials.getRange("A21:D21"));
financials.getRange("A22:A28").values = [
  ["營收"],
  ["營收成長率"],
  ["毛利率"],
  ["營業利益率"],
  ["營業活動現金流"],
  ["報表口徑自由現金流"],
  ["現金轉換率"],
];
const q25 = data.quarter_metrics[0];
const q26 = data.quarter_metrics[1];
financials.getRange("B22:C22").values = [[q25.revenue, q26.revenue]];
financials.getRange("B23:C23").formulas = [["", "=C22/B22-1"]];
financials.getRange("B24:C24").formulas = [[
  `=${q25.gross_profit}/B22`,
  `=${q26.gross_profit}/C22`,
]];
financials.getRange("B25:C25").formulas = [[
  `=${q25.operating_profit}/B22`,
  `=${q26.operating_profit}/C22`,
]];
financials.getRange("B26:C26").values = [[
  q25.operating_cash_flow,
  q26.operating_cash_flow,
]];
financials.getRange("B27:C27").formulas = [[
  `=B26-(${-q25.capex_ppe_cashflow - q25.capex_intangible_cashflow})`,
  `=C26-(${-q26.capex_ppe_cashflow - q26.capex_intangible_cashflow})`,
]];
financials.getRange("B28:C28").formulas = [[
  `=B26/${q25.net_income}`,
  `=C26/${q26.net_income}`,
]];
financials.getRange("D22:D28").values = [
  ["合併營收"],
  ["2026 Q1 / 2025 Q1 - 1"],
  ["Gross profit / Revenue"],
  ["Operating profit / Revenue"],
  ["合併現金流量表"],
  ["Operating cash flow - Capex"],
  ["Operating cash flow / Net income"],
];
financials.getRange("B22:C22").format.numberFormat = amountFmt;
financials.getRange("B23:C25").format.numberFormat = percentFmt;
financials.getRange("B26:C27").format.numberFormat = amountFmt;
financials.getRange("B28:C28").format.numberFormat = percentFmt;
financials.getRange("B22:C22").format.font.color = colors.green;
financials.getRange("B26:C26").format.font.color = colors.green;

financials.getRange("I3:K8").values = [
  ["年度", "營收", "營業利益率"],
  ...data.annual_metrics.map((row, i) => [
    row.period,
    null,
    null,
  ]),
];
financials.getRange("M3:N8").values = [
  ["年度", "營業利益率"],
  ...data.annual_metrics.map((row) => [row.period, null]),
];
for (let i = 0; i < 5; i += 1) {
  const rowNo = i + 4;
  const sourceCol = colLetter(i + 2);
  financials.getRange(`J${rowNo}:K${rowNo}`).formulas = [[
    `=${sourceCol}4`,
    `=${sourceCol}7`,
  ]];
  financials.getRange(`N${rowNo}`).formulas = [[`=${sourceCol}7`]];
}
const revenueChart = financials.charts.add(
  "line",
  financials.getRange("I3:J8"),
);
revenueChart.title = "五年營收趨勢（TWD 仟元）";
revenueChart.hasLegend = false;
revenueChart.yAxis = { numberFormatCode: "#,##0" };
revenueChart.setPosition("I10", "P24");
const marginChart = financials.charts.add(
  "line",
  financials.getRange("M3:N8"),
);
marginChart.title = "五年營業利益率趨勢";
marginChart.hasLegend = false;
marginChart.yAxis = { numberFormatCode: "0.0%" };
marginChart.setPosition("Q10", "X24");

financials.getRange("A:G").format.columnWidth = 16;
financials.getRange("A:A").format.columnWidth = 28;
financials.getRange("G:G").format.columnWidth = 52;
financials.getRange("I:K").format.columnWidth = 15;
financials.getRange("M:N").format.columnWidth = 15;
financials.getRange("A1:X28").format.font.name = "Microsoft JhengHei";
financials.freezePanes.freezeRows(3);
financials.freezePanes.freezeColumns(1);

// Balance
title(balance, "A1:J2", "資本結構與淨負債（合併口徑）");
const balancePeriods = data.balance_metrics.map((row) => row.period);
balance.getRange("A3:H3").values = [[
  "指標",
  ...balancePeriods,
]];
header(balance.getRange("A3:H3"));
const balLabels = [
  "現金及約當現金",
  "金融資產合計",
  "採用權益法之投資",
  "短期借款",
  "流動租賃負債",
  "一年內到期長期負債",
  "長期借款",
  "非流動租賃負債",
  "權益總計",
  "有息負債",
  "嚴格淨負債",
  "非營運資產合計",
  "投控調整淨負債",
  "營業投入資本",
];
balance.getRange("A4:A17").values = balLabels.map((x) => [x]);
const balanceMetricKeys = [
  "cash_and_equivalents",
  "liquid_financial_assets",
  "equity_method_investments",
  "short_term_borrowings",
  "current_lease_liabilities",
  "current_portion_long_term_debt",
  "long_term_borrowings",
  "noncurrent_lease_liabilities",
  "total_equity",
];
for (let i = 0; i < balancePeriods.length; i += 1) {
  const col = colLetter(i + 2);
  const period = balancePeriods[i];
  const row = data.balance_metrics[i];
  for (let j = 0; j < balanceMetricKeys.length; j += 1) {
    const metric = balanceMetricKeys[j];
    const rowNo = j + 4;
    balance.getRange(`${col}${rowNo}`).values = [[row[metric]]];
    if (metric === "liquid_financial_assets") {
      workbook.comments.addThread(
        { cell: balance.getRange(`${col}${rowNo}`) },
        "Derived from consolidated balance-sheet source records: current/non-current FVPL, FVOCI and amortized-cost financial assets.",
      );
    } else {
      addSourceComment(
        balance,
        `${col}${rowNo}`,
        sourceRecord(period, metric),
      );
    }
  }
  balance.getRange(`${col}13`).formulas = [[
    `=SUM(${col}7:${col}11)`,
  ]];
  balance.getRange(`${col}14`).formulas = [[`=${col}13-${col}4`]];
  balance.getRange(`${col}15`).formulas = [[`=${col}5+${col}6`]];
  balance.getRange(`${col}16`).formulas = [[`=${col}14-${col}15`]];
  balance.getRange(`${col}17`).formulas = [[`=${col}12+${col}13-${col}4-${col}15`]];
}
balance.getRange("B4:H17").format.numberFormat = amountFmt;
balance.getRange("B4:H12").format.font.color = colors.green;
total(balance.getRange("A13:H17"));
balance.getRange("A20:H23").values = [
  ["定義", "公式", null, null, null, null, null, null],
  ["嚴格淨負債", "有息負債 - 現金及約當現金", null, null, null, null, null, null],
  ["投控調整淨負債", "嚴格淨負債 - 金融資產 - 採用權益法之投資", null, null, null, null, null, null],
  ["限制", "金融資產與權益法投資以最近一期帳面金額橋接，並非逐項市價 SOTP。", null, null, null, null, null, null],
];
header(balance.getRange("A20:H20"));
balance.getRange("B21:H23").merge(true);
balance.getRange("B21:H23").format.wrapText = true;
balance.getRange("A:A").format.columnWidth = 30;
balance.getRange("B:H").format.columnWidth = 17;
balance.getRange("A1:H23").format.font.name = "Microsoft JhengHei";
balance.freezePanes.freezeRows(3);
balance.freezePanes.freezeColumns(1);

// Assumptions
title(assumptions, "A1:L2", "估值假設（藍字為可調整輸入）");
assumptions.getRange("A4:D4").values = [[
  "一般假設",
  "數值",
  "單位",
  "來源／說明",
]];
header(assumptions.getRange("A4:D4"));
const baseCase = data.dcf.cases.Base;
assumptions.getRange("A5:D15").values = [
  ["估值日", new Date(data.dcf.valuation_date), "date", "TWSE 最新收盤資料日"],
  ["目前股價", data.market.closing_price, "TWD/share", data.market.source_url],
  ["流通股數", data.market.shares_outstanding_thousand, "thousand shares", "2026 Q1 普通股股本 13,272,125 仟元 / 面額 10 元"],
  ["投控調整淨負債", baseCase.adjusted_net_debt, "TWD thousand", "2026 Q1 合併報表；見 Balance"],
  ["標準化稅率", data.dcf.tax_rate, "%", "分析假設；高於近年有效稅率以保留安全邊際"],
  ["D&A / Revenue", baseCase.da_pct_revenue, "%", "分析假設；參考五年歷史水準"],
  ["Capex / Revenue", baseCase.capex_pct_revenue, "%", "分析假設；反映擴產需求"],
  ["NWC / Incremental Revenue", baseCase.nwc_pct_incremental_revenue, "%", "分析假設；反映伺服器存貨與應收帳款資金占用"],
  ["10Y 台灣公債", data.dcf.risk_free_rate, "%", data.dcf.risk_free_source],
  ["股權風險溢酬", data.dcf.erp_assumption, "%", "分析假設"],
  ["規模／流動性溢酬", data.dcf.size_liquidity_premium_assumption, "%", "分析假設"],
];
assumptions.getRange("B5").format.numberFormat = "yyyy-mm-dd";
assumptions.getRange("B6").format.numberFormat = perShareFmt;
assumptions.getRange("B7:B8").format.numberFormat = amountFmt;
assumptions.getRange("B9:B15").format.numberFormat = percentFmt;
assumptions.getRange("B9:B12").format.font.color = colors.inputBlue;
assumptions.getRange("B14:B15").format.font.color = colors.inputBlue;
assumptions.getRange("B5:B8").format.font.color = colors.green;
assumptions.getRange("B13").format.font.color = colors.green;
assumptions.getRange("B8").formulas = [["='Balance'!H16"]];
assumptions.getRange("D5:D15").format.wrapText = true;
addSourceComment(
  assumptions,
  "B8",
  sourceRecord("2026-03-31", "cash_and_equivalents"),
);
workbook.comments.addThread(
  { cell: assumptions.getRange("B13") },
  `Source: Central Bank of the Republic of China | As-of: 2026-06-09 | ` +
    `10-year government bond weighted-average accepted yield 1.7480% | ${data.dcf.risk_free_source}`,
);

section(assumptions, "A18:L18", "情境假設");
assumptions.getRange("A19:L19").values = [[
  "情境",
  "2026E Growth",
  "2027E Growth",
  "2028E Growth",
  "2029E Growth",
  "2030E Growth",
  "2026E EBIT %",
  "2027E EBIT %",
  "2028E EBIT %",
  "2029E EBIT %",
  "2030E EBIT %",
  "WACC / TGR",
]];
header(assumptions.getRange("A19:L19"));
const scenarioNames = ["Bear", "Base", "Bull"];
for (let i = 0; i < scenarioNames.length; i += 1) {
  const caseName = scenarioNames[i];
  const rowNo = 20 + i;
  const c = data.dcf.cases[caseName];
  assumptions.getRange(`A${rowNo}:K${rowNo}`).values = [[
    caseName,
    ...c.revenue_growth,
    ...c.operating_margin,
  ]];
  assumptions.getRange(`L${rowNo}`).values = [[
    `${(c.wacc * 100).toFixed(1)}% / ${(c.terminal_growth * 100).toFixed(1)}%`,
  ]];
}
assumptions.getRange("B20:K22").format.numberFormat = percentFmt;
assumptions.getRange("B20:K22").format.font.color = colors.inputBlue;
assumptions.getRange("A24:D24").values = [["情境", "WACC", "終值成長率", "備註"]];
header(assumptions.getRange("A24:D24"));
for (let i = 0; i < scenarioNames.length; i += 1) {
  const caseName = scenarioNames[i];
  const rowNo = 25 + i;
  const c = data.dcf.cases[caseName];
  assumptions.getRange(`A${rowNo}:D${rowNo}`).values = [[
    caseName,
    c.wacc,
    c.terminal_growth,
    "分析假設；非公司指引",
  ]];
}
assumptions.getRange("B25:C27").format.numberFormat = percentFmt;
assumptions.getRange("B25:C27").format.font.color = colors.inputBlue;
assumptions.getRange("A:A").format.columnWidth = 30;
assumptions.getRange("B:C").format.columnWidth = 18;
assumptions.getRange("D:D").format.columnWidth = 64;
assumptions.getRange("E:L").format.columnWidth = 15;
assumptions.getRange("A1:L27").format.font.name = "Microsoft JhengHei";
assumptions.freezePanes.freezeRows(4);

// DCF
title(dcf, "A1:H2", "Base Case DCF（FCFF，TWD 仟元）");
dcf.getRange("A4:G4").values = [[
  "項目",
  "2025A",
  "2026E",
  "2027E",
  "2028E",
  "2029E",
  "2030E",
]];
header(dcf.getRange("A4:G4"));
dcf.getRange("A5:A18").values = [
  ["營收成長率"],
  ["營收"],
  ["營業利益率"],
  ["EBIT"],
  ["稅率"],
  ["NOPAT"],
  ["D&A"],
  ["Capex"],
  ["營收增量"],
  ["Change in NWC"],
  ["FCFF"],
  ["Discount factor"],
  ["PV of FCFF"],
  ["終值成長率"],
];
dcf.getRange("B5").values = [[null]];
dcf.getRange("B6").formulas = [["='Financials'!F4"]];
dcf.getRange("B7").formulas = [["='Financials'!F7"]];
dcf.getRange("B8").formulas = [["=B6*B7"]];
dcf.getRange("B9").formulas = [["='Assumptions'!B9"]];
dcf.getRange("B10").formulas = [["=B8*(1-B9)"]];
dcf.getRange("B11").formulas = [["='Financials'!F10"]];
dcf.getRange("B12").formulas = [["='Financials'!F11"]];
dcf.getRange("B13:B17").values = [[null], [null], [null], [null], [null]];
dcf.getRange("B18").formulas = [["='Assumptions'!C26"]];
for (let i = 0; i < 5; i += 1) {
  const col = colLetter(i + 3);
  const prior = colLetter(i + 2);
  const assumptionCol = colLetter(i + 2);
  dcf.getRange(`${col}5`).formulas = [[
    `='Assumptions'!${assumptionCol}21`,
  ]];
  dcf.getRange(`${col}6`).formulas = [[`=${prior}6*(1+${col}5)`]];
  dcf.getRange(`${col}7`).formulas = [[
    `='Assumptions'!${colLetter(i + 7)}21`,
  ]];
  dcf.getRange(`${col}8`).formulas = [[`=${col}6*${col}7`]];
  dcf.getRange(`${col}9`).formulas = [["='Assumptions'!B9"]];
  dcf.getRange(`${col}10`).formulas = [[`=${col}8*(1-${col}9)`]];
  dcf.getRange(`${col}11`).formulas = [[
    `=${col}6*'Assumptions'!B10`,
  ]];
  dcf.getRange(`${col}12`).formulas = [[
    `=${col}6*'Assumptions'!B11`,
  ]];
  dcf.getRange(`${col}13`).formulas = [[`=${col}6-${prior}6`]];
  dcf.getRange(`${col}14`).formulas = [[
    `=${col}13*'Assumptions'!B12`,
  ]];
  dcf.getRange(`${col}15`).formulas = [[
    `=${col}10+${col}11-${col}12-${col}14`,
  ]];
  dcf.getRange(`${col}16`).formulas = [[
    `=1/(1+'Assumptions'!B26)^${i + 1}`,
  ]];
  dcf.getRange(`${col}17`).formulas = [[`=${col}15*${col}16`]];
  dcf.getRange(`${col}18`).formulas = [["='Assumptions'!C26"]];
}
dcf.getRange("A20:B28").values = [
  ["估值橋接", "數值"],
  ["PV of Forecast FCFF", null],
  ["Terminal FCFF", null],
  ["Terminal Value", null],
  ["PV of Terminal Value", null],
  ["Enterprise Value", null],
  ["Adjusted Net Debt", null],
  ["Equity Value", null],
  ["Value / Share", null],
];
header(dcf.getRange("A20:B20"));
dcf.getRange("B21:B28").formulas = [
  ["=SUM(C17:G17)"],
  ["=G15*(1+G18)"],
  ["=B22/('Assumptions'!B26-G18)"],
  ["=B23*G16"],
  ["=SUM(B21,B24)"],
  ["='Assumptions'!B8"],
  ["=B25-B26"],
  ["=B27/'Assumptions'!B7"],
];
dcf.getRange("B5:G5").format.numberFormat = percentFmt;
dcf.getRange("B6:G6").format.numberFormat = amountFmt;
dcf.getRange("B7:G7").format.numberFormat = percentFmt;
dcf.getRange("B8:G8").format.numberFormat = amountFmt;
dcf.getRange("B9:G9").format.numberFormat = percentFmt;
dcf.getRange("B10:G10").format.numberFormat = amountFmt;
dcf.getRange("B11:G15").format.numberFormat = amountFmt;
dcf.getRange("B16:G16").format.numberFormat = "0.000x";
dcf.getRange("B17:G17").format.numberFormat = amountFmt;
dcf.getRange("B18:G18").format.numberFormat = percentFmt;
dcf.getRange("B21:B27").format.numberFormat = amountFmt;
dcf.getRange("B28").format.numberFormat = perShareFmt;
total(dcf.getRange("A15:G15"));
total(dcf.getRange("A25:B28"));
workbook.comments.addThread(
  { cell: dcf.getRange("B28") },
  "Base DCF output. The model uses consolidated data with a core working-capital proxy; see Cover and Assumptions for limitations.",
);
dcf.getRange("A:A").format.columnWidth = 30;
dcf.getRange("B:G").format.columnWidth = 16;
dcf.getRange("A1:H28").format.font.name = "Microsoft JhengHei";
dcf.freezePanes.freezeRows(4);

// Scenarios
title(scenarios, "A1:G2", "DCF 情境分析");
scenarios.getRange("A4:D4").values = [["項目", "Bear", "Base", "Bull"]];
header(scenarios.getRange("A4:D4"));
scenarios.getRange("A5:A26").values = [
  ["WACC"],
  ["終值成長率"],
  ["2026E Growth"],
  ["2027E Growth"],
  ["2028E Growth"],
  ["2029E Growth"],
  ["2030E Growth"],
  ["2026E EBIT %"],
  ["2027E EBIT %"],
  ["2028E EBIT %"],
  ["2029E EBIT %"],
  ["2030E EBIT %"],
  ["2026E Revenue"],
  ["2027E Revenue"],
  ["2028E Revenue"],
  ["2029E Revenue"],
  ["2030E Revenue"],
  ["PV Forecast FCFF"],
  ["PV Terminal Value"],
  ["Enterprise Value"],
  ["Equity Value"],
  ["Value / Share"],
];
for (let i = 0; i < scenarioNames.length; i += 1) {
  const col = colLetter(i + 2);
  const assumpRow = 25 + i;
  const driverRow = 20 + i;
  scenarios.getRange(`${col}5`).formulas = [[`='Assumptions'!B${assumpRow}`]];
  scenarios.getRange(`${col}6`).formulas = [[`='Assumptions'!C${assumpRow}`]];
  for (let j = 0; j < 5; j += 1) {
    scenarios.getRange(`${col}${7 + j}`).formulas = [[
      `='Assumptions'!${colLetter(j + 2)}${driverRow}`,
    ]];
    scenarios.getRange(`${col}${12 + j}`).formulas = [[
      `='Assumptions'!${colLetter(j + 7)}${driverRow}`,
    ]];
  }
  scenarios.getRange(`${col}17`).formulas = [[
    `='Financials'!F4*(1+${col}7)`,
  ]];
  for (let j = 1; j < 5; j += 1) {
    const rowNo = 17 + j;
    scenarios.getRange(`${col}${rowNo}`).formulas = [[
      `=${col}${rowNo - 1}*(1+${col}${7 + j})`,
    ]];
  }
  const fcffTerms = [];
  for (let j = 0; j < 5; j += 1) {
    const revRow = 17 + j;
    const marginRow = 12 + j;
    const priorRevenue =
      j === 0 ? "'Financials'!F4" : `${col}${revRow - 1}`;
    fcffTerms.push(
      `(${col}${revRow}*${col}${marginRow}*(1-'Assumptions'!B9)+` +
        `${col}${revRow}*'Assumptions'!B10-${col}${revRow}*'Assumptions'!B11-` +
        `(${col}${revRow}-${priorRevenue})*'Assumptions'!B12)/(1+${col}5)^${j + 1}`,
    );
  }
  scenarios.getRange(`${col}22`).formulas = [[`=SUM(${fcffTerms.join(",")})`]];
  const lastFcff =
    `(${col}21*${col}16*(1-'Assumptions'!B9)+${col}21*'Assumptions'!B10-` +
    `${col}21*'Assumptions'!B11-(${col}21-${col}20)*'Assumptions'!B12)`;
  scenarios.getRange(`${col}23`).formulas = [[
    `=${lastFcff}*(1+${col}6)/(${col}5-${col}6)/(1+${col}5)^5`,
  ]];
  scenarios.getRange(`${col}24`).formulas = [[`=SUM(${col}22:${col}23)`]];
  scenarios.getRange(`${col}25`).formulas = [[
    `=${col}24-'Assumptions'!B8`,
  ]];
  scenarios.getRange(`${col}26`).formulas = [[
    `=${col}25/'Assumptions'!B7`,
  ]];
}
scenarios.getRange("B5:D16").format.numberFormat = percentFmt;
scenarios.getRange("B17:D25").format.numberFormat = amountFmt;
scenarios.getRange("B26:D26").format.numberFormat = perShareFmt;
total(scenarios.getRange("A22:D26"));
scenarios.getRange("F4:G8").values = [
  ["情境", "每股價值"],
  ["Bear", null],
  ["Base", null],
  ["Bull", null],
  ["目前股價", data.market.closing_price],
];
for (let i = 0; i < 3; i += 1) {
  scenarios.getRange(`G${5 + i}`).formulas = [[
    `=${colLetter(i + 2)}26`,
  ]];
}
scenarios.getRange("G5:G8").format.numberFormat = perShareFmt;
const scenarioChart = scenarios.charts.add(
  "bar",
  scenarios.getRange("F4:G8"),
);
scenarioChart.title = "DCF 情境價值 vs. 市價";
scenarioChart.hasLegend = false;
scenarioChart.yAxis = { numberFormatCode: "NT$0" };
scenarioChart.setPosition("F10", "M25");
scenarios.getRange("A:A").format.columnWidth = 30;
scenarios.getRange("B:D").format.columnWidth = 17;
scenarios.getRange("F:G").format.columnWidth = 16;
scenarios.getRange("A1:M26").format.font.name = "Microsoft JhengHei";
scenarios.freezePanes.freezeRows(4);

// Sensitivity
title(sensitivity, "A1:H2", "Base DCF 敏感度：WACC × 終值成長率");
sensitivity.getRange("A4:F4").values = [[
  "WACC \\ TGR",
  ...data.dcf.sensitivity_terminal_growth,
]];
header(sensitivity.getRange("A4:F4"));
const waccs = data.dcf.sensitivity.map((row) => row.wacc);
for (let i = 0; i < waccs.length; i += 1) {
  const rowNo = 5 + i;
  sensitivity.getRange(`A${rowNo}`).values = [[waccs[i]]];
  for (let j = 0; j < data.dcf.sensitivity_terminal_growth.length; j += 1) {
    const col = colLetter(j + 2);
    const formula =
      `=(SUM('DCF'!C15/(1+$A${rowNo})^1,'DCF'!D15/(1+$A${rowNo})^2,` +
      `'DCF'!E15/(1+$A${rowNo})^3,'DCF'!F15/(1+$A${rowNo})^4,` +
      `'DCF'!G15/(1+$A${rowNo})^5)+` +
      `'DCF'!G15*(1+${col}$4)/($A${rowNo}-${col}$4)/(1+$A${rowNo})^5-` +
      `'Assumptions'!B8)/'Assumptions'!B7`;
    sensitivity.getRange(`${col}${rowNo}`).formulas = [[formula]];
  }
}
sensitivity.getRange("A5:A9").format.numberFormat = percentFmt;
sensitivity.getRange("B4:F4").format.numberFormat = percentFmt;
sensitivity.getRange("B5:F9").format.numberFormat = perShareFmt;
sensitivity.getRange("B5:F9").conditionalFormats.add("colorScale", {
  criteria: [
    { type: "lowestValue", color: "#F8696B" },
    { type: "percentile", value: 50, color: "#FFEB84" },
    { type: "highestValue", color: "#63BE7B" },
  ],
});
sensitivity.getRange("A12:F16").values = [
  ["閱讀方式", "每格均重新計算 FCFF 折現及終值，不是貼值。", null, null, null, null],
  ["主要風險", "WACC 接近終值成長率時，估值會非線性放大。", null, null, null, null],
  ["市場價格", data.market.closing_price, null, null, null, null],
  ["Base DCF", null, null, null, null, null],
  ["限制", "投控資產橋接及伺服器營運資金需求使估值較一般單一製造業更敏感。", null, null, null, null],
];
sensitivity.getRange("B15").formulas = [["='DCF'!B28"]];
sensitivity.getRange("B14:B15").format.numberFormat = perShareFmt;
sensitivity.getRange("B12:F16").merge(true);
sensitivity.getRange("B12:F16").format.wrapText = true;
sensitivity.getRange("A:A").format.columnWidth = 22;
sensitivity.getRange("B:F").format.columnWidth = 18;
sensitivity.getRange("A1:H16").format.font.name = "Microsoft JhengHei";

// Reverse DCF
title(reverseDcf, "A1:H2", "反向 DCF：目前股價隱含的成長與利潤率");
reverseDcf.getRange("A4:B9").values = [
  ["目前股價", data.market.closing_price],
  ["Base WACC", null],
  ["Base TGR", null],
  ["隱含固定營收成長率（無解則空白）", null],
  ["隱含固定營業利益率", null],
  ["營收成長率求解狀態", null],
];
reverseDcf.getRange("B5").formulas = [["='Assumptions'!B26"]];
reverseDcf.getRange("B6").formulas = [["='Assumptions'!C26"]];
reverseDcf.getRange("B7").formulas = [[
  '=IF(MIN(C12:C52)<=0.25,INDEX(A12:A52,MATCH(MIN(C12:C52),C12:C52,0)),"")',
]];
reverseDcf.getRange("B8").formulas = [["=INDEX(E12:E52,MATCH(MIN(G12:G52),G12:G52,0))"]];
reverseDcf.getRange("B9").formulas = [[
  '=IF(MIN(C12:C52)<=0.25,"SOLVED","NO SOLUTION IN TEST RANGE")',
]];
reverseDcf.getRange("B4").format.numberFormat = perShareFmt;
reverseDcf.getRange("B5:B8").format.numberFormat = percentFmt;
reverseDcf.getRange("A4:A9").format = {
  fill: colors.lightBlue,
  font: { bold: true },
};

reverseDcf.getRange("A10:C10").values = [[
  "固定營收成長率",
  "模型每股價值",
  "與市價絕對差",
]];
header(reverseDcf.getRange("A10:C10"));
for (let i = 0; i <= 40; i += 1) {
  const rowNo = 12 + i;
  const growth = i * 0.005;
  reverseDcf.getRange(`A${rowNo}`).values = [[growth]];
  const rev = [];
  for (let year = 1; year <= 5; year += 1) {
    rev.push(`'Financials'!F4*(1+$A${rowNo})^${year}`);
  }
  const fcffs = rev.map((r, j) => {
    const prior = j === 0 ? "'Financials'!F4" : rev[j - 1];
    const marginRef = `'Assumptions'!${colLetter(j + 7)}21`;
    return `(${r}*${marginRef}*(1-'Assumptions'!B9)+${r}*'Assumptions'!B10-${r}*'Assumptions'!B11-(${r}-${prior})*'Assumptions'!B12)`;
  });
  const pvTerms = fcffs.map((f, j) => `${f}/(1+'Assumptions'!B26)^${j + 1}`);
  reverseDcf.getRange(`B${rowNo}`).formulas = [[
    `=(SUM(${pvTerms.join(",")})+${fcffs[4]}*(1+'Assumptions'!C26)/` +
      `('Assumptions'!B26-'Assumptions'!C26)/(1+'Assumptions'!B26)^5-` +
      `'Assumptions'!B8)/'Assumptions'!B7`,
  ]];
  reverseDcf.getRange(`C${rowNo}`).formulas = [[
    `=ABS(B${rowNo}-$B$4)`,
  ]];
}
reverseDcf.getRange("A12:A52").format.numberFormat = percentFmt;
reverseDcf.getRange("B12:C52").format.numberFormat = perShareFmt;

reverseDcf.getRange("E10:G10").values = [[
  "固定營業利益率",
  "模型每股價值",
  "與市價絕對差",
]];
header(reverseDcf.getRange("E10:G10"));
for (let i = 0; i <= 40; i += 1) {
  const rowNo = 12 + i;
  const margin = i * 0.0025;
  reverseDcf.getRange(`E${rowNo}`).values = [[margin]];
  const rev = [];
  for (let year = 1; year <= 5; year += 1) {
    let expression = "'Financials'!F4";
    for (let k = 0; k < year; k += 1) {
      expression += `*(1+'Assumptions'!${colLetter(k + 2)}21)`;
    }
    rev.push(expression);
  }
  const fcffs = rev.map((r, j) => {
    const prior = j === 0 ? "'Financials'!F4" : rev[j - 1];
    return `(${r}*$E${rowNo}*(1-'Assumptions'!B9)+${r}*'Assumptions'!B10-${r}*'Assumptions'!B11-(${r}-${prior})*'Assumptions'!B12)`;
  });
  const pvTerms = fcffs.map((f, j) => `${f}/(1+'Assumptions'!B26)^${j + 1}`);
  reverseDcf.getRange(`F${rowNo}`).formulas = [[
    `=(SUM(${pvTerms.join(",")})+${fcffs[4]}*(1+'Assumptions'!C26)/` +
      `('Assumptions'!B26-'Assumptions'!C26)/(1+'Assumptions'!B26)^5-` +
      `'Assumptions'!B8)/'Assumptions'!B7`,
  ]];
  reverseDcf.getRange(`G${rowNo}`).formulas = [[
    `=ABS(F${rowNo}-$B$4)`,
  ]];
}
reverseDcf.getRange("E12:E52").format.numberFormat = percentFmt;
reverseDcf.getRange("F12:G52").format.numberFormat = perShareFmt;
reverseDcf.getRange("A:A").format.columnWidth = 30;
reverseDcf.getRange("B:C").format.columnWidth = 18;
reverseDcf.getRange("D:D").format.columnWidth = 3;
reverseDcf.getRange("E:E").format.columnWidth = 22;
reverseDcf.getRange("F:G").format.columnWidth = 18;
reverseDcf.getRange("A1:H52").format.font.name = "Microsoft JhengHei";
reverseDcf.freezePanes.freezeRows(10);

// Historical valuation
title(history, "A1:I2", "歷史估值區間（TWSE 交易日資料）");
history.getRange("A4:H4").values = [[
  "倍數",
  "樣本數",
  "Min",
  "P05",
  "P25",
  "Median",
  "P75",
  "P95",
]];
header(history.getRange("A4:H4"));
history.getRange("A5:H7").values = [
  [
    "P/E",
    data.valuation_history.pe_stats.count,
    data.valuation_history.pe_stats.min,
    data.valuation_history.pe_stats.p05,
    data.valuation_history.pe_stats.p25,
    data.valuation_history.pe_stats.median,
    data.valuation_history.pe_stats.p75,
    data.valuation_history.pe_stats.p95,
  ],
  [
    "P/B",
    data.valuation_history.pb_stats.count,
    data.valuation_history.pb_stats.min,
    data.valuation_history.pb_stats.p05,
    data.valuation_history.pb_stats.p25,
    data.valuation_history.pb_stats.median,
    data.valuation_history.pb_stats.p75,
    data.valuation_history.pb_stats.p95,
  ],
  [
    "Dividend Yield",
    data.valuation_history.dividend_yield_stats.count,
    data.valuation_history.dividend_yield_stats.min / 100,
    data.valuation_history.dividend_yield_stats.p05 / 100,
    data.valuation_history.dividend_yield_stats.p25 / 100,
    data.valuation_history.dividend_yield_stats.median / 100,
    data.valuation_history.dividend_yield_stats.p75 / 100,
    data.valuation_history.dividend_yield_stats.p95 / 100,
  ],
];
history.getRange("C5:H6").format.numberFormat = multipleFmt;
history.getRange("C7:H7").format.numberFormat = percentFmt;
history.getRange("A9:C13").values = [
  ["目前估值", "數值", "歷史位置解讀"],
  ["P/E", data.peer_valuation.rows[0].pe, "接近歷史 P25，低於歷史中位數"],
  ["P/B", data.peer_valuation.rows[0].pb, "高於歷史中位數、低於 P75"],
  ["Dividend Yield", data.peer_valuation.rows[0].dividend_yield, "需搭配股利可持續性判斷"],
  ["資料期間", data.valuation_history.period, "P/E 在低獲利年度會失真，故同時觀察 P/B"],
];
header(history.getRange("A9:C9"));
history.getRange("B10:B11").format.numberFormat = multipleFmt;
history.getRange("B12").format.numberFormat = percentFmt;
history.getRange("C10:C13").format.wrapText = true;

history.getRange("A16:E16").values = [[
  "日期",
  "P/E",
  "P/B",
  "殖利率",
  "來源",
]];
header(history.getRange("A16:E16"));
const histRows = data.valuation_history.observations.map((row) => [
  row.date,
  row.pe,
  row.pb,
  row.dividend_yield === null ? null : row.dividend_yield / 100,
  row.source_url,
]);
if (histRows.length > 0) {
  history
    .getRange(`A17:E${16 + histRows.length}`)
    .values = histRows;
  history
    .getRange(`B17:C${16 + histRows.length}`)
    .format.numberFormat = multipleFmt;
  history
    .getRange(`D17:D${16 + histRows.length}`)
    .format.numberFormat = percentFmt;
}
history.getRange("A:A").format.columnWidth = 20;
history.getRange("B:H").format.columnWidth = 15;
history.getRange("C:C").format.columnWidth = 44;
history.getRange("E:E").format.columnWidth = 70;
history.getRange(`A1:I${16 + histRows.length}`).format.font.name =
  "Microsoft JhengHei";
history.freezePanes.freezeRows(16);

// Peer comps
title(peers, "A1:H2", `同業估值比較（TWSE，${data.metadata.market_data_as_of}）`);
peers.getRange("A4:F4").values = [[
  "代號",
  "公司",
  "P/E",
  "P/B",
  "殖利率",
  "來源",
]];
header(peers.getRange("A4:F4"));
const peerRows = data.peer_valuation.rows.map((row) => [
  row.code,
  row.name,
  row.pe,
  row.pb,
  row.dividend_yield,
  row.source_url,
]);
peers.getRange(`A5:F${4 + peerRows.length}`).values = peerRows;
peers.getRange(`C5:D${4 + peerRows.length}`).format.numberFormat = multipleFmt;
peers.getRange(`E5:E${4 + peerRows.length}`).format.numberFormat = percentFmt;
peers.getRange("A5:F5").format.fill = colors.lightBlue;
peers.getRange("A9:G10").values = [
  ["估值方法", "神達基準", "同業中位數", "隱含價格", "目前股價", "折溢價", "輸出"],
  ["P/E", null, null, null, data.market.closing_price, null, null],
];
header(peers.getRange("A9:G9"));
peers.getRange("A10:G10").values = [[
  "P/E",
  data.peer_valuation.target_eps_implied_by_twse_pe,
  data.peer_valuation.peer_medians.pe,
  null,
  data.market.closing_price,
  null,
  null,
]];
peers.getRange("D10").formulas = [["=B10*C10"]];
peers.getRange("F10").formulas = [["=D10/E10-1"]];
peers.getRange("G10").formulas = [["=D10"]];
peers.getRange("A11:G11").values = [[
  "P/B",
  data.peer_valuation.target_bvps_implied_by_twse_pb,
  data.peer_valuation.peer_medians.pb,
  null,
  data.market.closing_price,
  null,
  null,
]];
peers.getRange("D11").formulas = [["=B11*C11"]];
peers.getRange("F11").formulas = [["=D11/E11-1"]];
peers.getRange("G11").formulas = [["=D11"]];
peers.getRange("B10:B11").format.numberFormat = "0.00";
peers.getRange("C10:C11").format.numberFormat = multipleFmt;
peers.getRange("D10:E11").format.numberFormat = perShareFmt;
peers.getRange("F10:F11").format.numberFormat = percentFmt;
peers.getRange("G10:G11").format.numberFormat = perShareFmt;
peers.getRange("A14:F17").merge(true);
peers.getRange("A14").values = [[
  data.peer_valuation.selection_note +
    " P/E 可直接比較；P/B 受神達投控金融資產與同業資本結構差異影響，僅作交叉檢查。",
]];
peers.getRange("A14:F17").format = {
  fill: colors.paleYellow,
  wrapText: true,
  verticalAlignment: "top",
};
peers.getRange("A:A").format.columnWidth = 16;
peers.getRange("B:B").format.columnWidth = 20;
peers.getRange("C:E").format.columnWidth = 15;
peers.getRange("F:F").format.columnWidth = 70;
peers.getRange("G:G").format.columnWidth = 16;
peers.getRange("A1:H17").format.font.name = "Microsoft JhengHei";

// Sources
title(sources, "A1:M2", "來源與稽核軌跡");
sources.getRange("A3:M3").values = [[
  "Record ID",
  "Period",
  "Metric",
  "Value",
  "Unit",
  "Scope",
  "File",
  "PDF Page",
  "Line Code",
  "Source Role",
  "Method",
  "SHA-256",
  "Formula / Note",
]];
header(sources.getRange("A3:M3"));
const sourceRows = data.source_records.map((row) => [
  row.record_id,
  row.period,
  row.metric_label,
  row.value,
  `${row.currency} ${row.unit}`,
  row.scope,
  row.source_file,
  row.pdf_page,
  row.line_code,
  row.source_role,
  row.extraction_method,
  row.source_sha256,
  row.formula,
]);
sources.getRange(`A4:M${3 + sourceRows.length}`).values = sourceRows;
sources.getRange(`D4:D${3 + sourceRows.length}`).format.numberFormat = amountFmt;
sources.getRange(`A4:M${3 + sourceRows.length}`).format.font.color = colors.black;
sources.getRange("A:A").format.columnWidth = 28;
sources.getRange("B:B").format.columnWidth = 16;
sources.getRange("C:C").format.columnWidth = 32;
sources.getRange("D:D").format.columnWidth = 16;
sources.getRange("E:F").format.columnWidth = 18;
sources.getRange("G:G").format.columnWidth = 40;
sources.getRange("H:J").format.columnWidth = 15;
sources.getRange("K:K").format.columnWidth = 38;
sources.getRange("L:L").format.columnWidth = 68;
sources.getRange("M:M").format.columnWidth = 70;
sources.getRange(`A1:M${3 + sourceRows.length}`).format.font.name =
  "Microsoft JhengHei";
sources.getRange(`G4:M${3 + sourceRows.length}`).format.wrapText = true;
sources.freezePanes.freezeRows(3);

// Checks
title(checks, "A1:G2", "模型檢查");
checks.getRange("A4:G4").values = [[
  "Check",
  "Actual",
  "Expected",
  "Difference",
  "Tolerance",
  "Status",
  "Notes",
]];
header(checks.getRange("A4:G4"));
checks.getRange("A5:A14").values = [
  ["年度覆蓋"],
  ["報表口徑"],
  ["FCF 公式"],
  ["營運資金前 FCFF 公式"],
  ["債務加總"],
  ["嚴格淨負債"],
  ["DCF調整淨負債（最新期）"],
  ["DCF EV 加總"],
  ["DCF 權益橋接"],
  ["敏感度條件"],
];
checks.getRange("B5:E14").values = [
  [5, 5, null, 0],
  [1, 1, null, 0],
  [null, null, null, 0.5],
  [null, null, null, 0.5],
  [null, null, null, 0.5],
  [null, null, null, 0.5],
  [null, null, null, 0.5],
  [null, null, null, 0.5],
  [null, null, null, 0.5],
  [1, 1, null, 0],
];
checks.getRange("B7:D13").formulas = [
  ["='Financials'!F13", "='Financials'!F12-'Financials'!F11", "=B7-C7"],
  ["='Financials'!F15", "='Financials'!F9+'Financials'!F10-'Financials'!F11-'Financials'!F14", "=B8-C8"],
  ["='Balance'!H13", "=SUM('Balance'!H7:H11)", "=B9-C9"],
  ["='Balance'!H14", "='Balance'!H13-'Balance'!H4", "=B10-C10"],
  ["='Assumptions'!B8", "='Balance'!H16", "=B11-C11"],
  ["='DCF'!B25", "=SUM('DCF'!B21,'DCF'!B24)", "=B12-C12"],
  ["='DCF'!B27", "='DCF'!B25-'DCF'!B26", "=B13-C13"],
];
checks.getRange("D5:D6").formulas = [["=B5-C5"], ["=B6-C6"]];
checks.getRange("D14").formulas = [["=B14-C14"]];
for (let rowNo = 5; rowNo <= 14; rowNo += 1) {
  checks.getRange(`F${rowNo}`).formulas = [[
    `=IF(ABS(D${rowNo})<=E${rowNo},"OK","FAIL")`,
  ]];
}
checks.getRange("G5:G14").values = [
  ["FY2021-FY2025"],
  ["全部來源均為合併報表"],
  ["OCF - Capex"],
  ["NOPAT + D&A - Capex - ΔNWC proxy"],
  ["五項有息負債"],
  ["Debt - Cash"],
  ["DCF input must equal latest Balance adjusted net debt"],
  ["PV forecast + PV terminal"],
  ["EV - adjusted net debt"],
  ["WACC > TGR in all scenarios"],
];
checks.getRange("A17:B22").values = [
  ["MODEL STATUS", null],
  ["Data contract", data.validation.status],
  ["Contract version", data.validation.schema_version],
  ["Source records", data.validation.source_record_count],
  ["Formula error scan", "由最終驗證腳本執行"],
  ["Finance audit", "來源、公式、情境與估值橋接均需通過"],
];
checks.getRange("B17").formulas = [[
  '=IF(AND(COUNTIF(F5:F14,"FAIL")=0,B18="PASS"),"PASS","FAIL")',
]];
checks.getRange("A17:B17").format = {
  fill: colors.navy,
  font: { bold: true, color: colors.white },
};
checks.getRange("B5:F14").format.numberFormat = amountFmt;
checks.getRange("F5:F14").conditionalFormats.addCustom('=F5="OK"', {
  fill: colors.paleGreen,
  font: { color: "#006100", bold: true },
});
checks.getRange("F5:F14").conditionalFormats.addCustom('=F5="FAIL"', {
  fill: colors.paleRed,
  font: { color: colors.red, bold: true },
});
checks.getRange("A:A").format.columnWidth = 28;
checks.getRange("B:F").format.columnWidth = 16;
checks.getRange("G:G").format.columnWidth = 48;
checks.getRange("A1:G22").format.font.name = "Microsoft JhengHei";
checks.freezePanes.freezeRows(4);

// Common finishing
for (const sheet of [
  cover,
  diagnosticsSheet,
  financials,
  balance,
  assumptions,
  dcf,
  reverseDcf,
  scenarios,
  sensitivity,
  history,
  peers,
  sources,
  checks,
]) {
  const used = sheet.getUsedRange();
  if (used) {
    used.format.verticalAlignment = "center";
  }
}

await fs.mkdir(outputDir, { recursive: true });
await fs.mkdir(previewDir, { recursive: true });
const xlsx = await SpreadsheetFile.exportXlsx(workbook);
await xlsx.save(outputPath);

const previewRanges = {
  Cover: "A1:J25",
  Diagnostics: "A1:H26",
  Financials: "A1:X28",
  Balance: "A1:H23",
  Assumptions: "A1:L27",
  DCF: "A1:H28",
  Reverse_DCF: "A1:H52",
  Scenarios: "A1:M26",
  Sensitivity: "A1:H16",
  Historical_Valuation: "A1:I30",
  Peer_Comps: "A1:H17",
  Sources: "A1:M30",
  Checks: "A1:G22",
};
for (const [sheetName, range] of Object.entries(previewRanges)) {
  const blob = await workbook.render({
    sheetName,
    range,
    scale: 1.2,
    format: "png",
  });
  await fs.writeFile(
    path.join(previewDir, `${sheetName}.png`),
    new Uint8Array(await blob.arrayBuffer()),
  );
}

const inspect = await workbook.inspect({
  kind: "sheet",
  include: "id,name",
  maxChars: 5000,
});
await fs.writeFile(
  `${outputPath}.inspect.ndjson`,
  inspect.ndjson,
  "utf8",
);
console.log(outputPath);
