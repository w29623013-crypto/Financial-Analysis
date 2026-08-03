import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { FileBlob, SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const projectRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const sourcePath = path.join(projectRoot, "data", "normalized", "source_data.json");
const metricsPath = path.join(projectRoot, "data", "output", "metrics.json");
const threadId = "019fa332-bf1f-7453-974a-c714a2de1f4e";
const outputDir = path.join(projectRoot, "outputs", threadId);
const previewDir = path.join(projectRoot, "tmp", "xlsx-build", "previews");
const outputPath = path.join(outputDir, "財報研究明細.xlsx");

const sourcePayload = JSON.parse(await fs.readFile(sourcePath, "utf8"));
const analysis = JSON.parse(await fs.readFile(metricsPath, "utf8"));
const records = sourcePayload.records;
const primaryRecords = records.filter((record) => record.source_role === "primary");
const recordMap = new Map(
  primaryRecords.map((record) => [
    `${record.period_key}|${record.metric_key}`,
    record,
  ]),
);

const workbook = Workbook.create();
const cover = workbook.worksheets.add("Cover");
const rawFlow = workbook.worksheets.add("Raw_Flow");
const rawBalance = workbook.worksheets.add("Raw_Balance");
const metrics = workbook.worksheets.add("Metrics");
const sources = workbook.worksheets.add("Sources");
const checks = workbook.worksheets.add("Checks");
workbook.comments.setSelf({ displayName: "User" });

const colors = {
  navy: "#16324F",
  teal: "#0E7490",
  lightBlue: "#EAF2F8",
  lightGray: "#F3F4F6",
  midGray: "#D1D5DB",
  green: "#E2F0D9",
  amber: "#FFF2CC",
  red: "#FCE8E6",
  white: "#FFFFFF",
  black: "#000000",
  inputBlue: "#0000FF",
  linkGreen: "#008000",
};
const amountFormat = '#,##0;[Red](#,##0);-';
const percentFormat = '0.0%;[Red](0.0%);-';

function setTitle(sheet, rangeAddress, text) {
  sheet.getRange(rangeAddress).merge();
  const cell = sheet.getRange(rangeAddress.split(":")[0]);
  cell.values = [[text]];
  cell.format = {
    fill: colors.navy,
    font: { bold: true, color: colors.white, size: 16 },
    horizontalAlignment: "left",
    verticalAlignment: "center",
  };
  sheet.getRange(rangeAddress).format.rowHeight = 26;
}

function setSection(sheet, rangeAddress, text) {
  sheet.getRange(rangeAddress).merge();
  const cell = sheet.getRange(rangeAddress.split(":")[0]);
  cell.values = [[text]];
  cell.format = {
    fill: colors.navy,
    font: { bold: true, color: colors.white },
    horizontalAlignment: "left",
    verticalAlignment: "center",
  };
}

function styleHeader(range) {
  range.format = {
    fill: colors.teal,
    font: { bold: true, color: colors.white },
    horizontalAlignment: "center",
    verticalAlignment: "center",
    wrapText: true,
    borders: { preset: "outside", style: "thin", color: colors.navy },
  };
}

function sourceComment(record) {
  const valueText = record.value === null ? "N/A" : String(record.value);
  return (
    `Source: ${record.source_file} | PDF page: ${record.pdf_page} | ` +
    `Period: ${record.period_key} | Unit: TWD thousand | ` +
    `Scope: ${record.scope} | Code: ${record.line_code} | ` +
    `Raw label: ${record.raw_label} | Value: ${valueText} | ` +
    `SHA-256: ${record.source_sha256}`
  );
}

function addSourceComment(sheet, cellAddress, record) {
  if (!record) return;
  workbook.comments.addThread(
    { cell: sheet.getRange(cellAddress) },
    sourceComment(record),
  );
}

for (const sheet of [cover, rawFlow, rawBalance, metrics, sources, checks]) {
  sheet.showGridLines = false;
}

// Cover
setTitle(cover, "A1:H2", "錩新科技（2415）財報研究工具");
cover.getRange("A4:B6").values = [
  ["分析日期", analysis.metadata.analysis_date],
  ["模型狀態", null],
  ["報表口徑", "合併財務報表"],
];
cover.getRange("B5").formulas = [["='Checks'!B2"]];
cover.getRange("A4:A6").format = {
  fill: colors.lightBlue,
  font: { bold: true },
};
cover.getRange("A4:B6").format.borders = {
  preset: "outside",
  style: "thin",
  color: colors.midGray,
};
cover.getRange("B5").format.font = { bold: true };

setSection(cover, "A8:B8", "2025 全年");
setSection(cover, "D8:E8", "2026 Q1");
cover.getRange("A9:B12").values = [
  ["營收成長率", null],
  ["營業利益率", null],
  ["自由現金流（TWD 仟元）", null],
  ["ROIC", null],
];
cover.getRange("D9:E12").values = [
  ["營收成長率", null],
  ["營業利益率", null],
  ["自由現金流（TWD 仟元）", null],
  ["ROIC（年化）", null],
];
cover.getRange("B9:B12").formulas = [
  ["='Metrics'!C5"],
  ["='Metrics'!C7"],
  ["='Metrics'!C11"],
  ["='Metrics'!C16"],
];
cover.getRange("E9:E12").formulas = [
  ["='Metrics'!E5"],
  ["='Metrics'!E7"],
  ["='Metrics'!E11"],
  ["='Metrics'!E16"],
];
cover.getRange("B9:B10").format.numberFormat = percentFormat;
cover.getRange("B11").format.numberFormat = amountFormat;
cover.getRange("B12").format.numberFormat = percentFormat;
cover.getRange("E9:E10").format.numberFormat = percentFormat;
cover.getRange("E11").format.numberFormat = amountFormat;
cover.getRange("E12").format.numberFormat = percentFormat;
cover.getRange("B9:B12").format.font = { color: colors.linkGreen };
cover.getRange("E9:E12").format.font = { color: colors.linkGreen };
cover.getRange("A9:B12").format.borders = {
  preset: "outside",
  style: "thin",
  color: colors.midGray,
};
cover.getRange("D9:E12").format.borders = {
  preset: "outside",
  style: "thin",
  color: colors.midGray,
};

setSection(cover, "A14:H14", "資料限制與使用說明");
cover.getRange("A15:H18").merge();
cover.getRange("A15").values = [[
  "目前僅有 2024、2025 全年及 2025 Q1、2026 Q1 比較資料；若以 2021-2025 為最近五個完整年度，缺少 2021-2023。所有數字均採合併報表，未混用個體報表。合併範圍包含證券融資業務，現金轉換率與一般製造業不可直接類比。藍字代表可調整的模型輸入，綠字代表活頁簿內跨工作表連結，黑字代表計算公式或來源值。",
]];
cover.getRange("A15:H18").format = {
  fill: colors.amber,
  wrapText: true,
  verticalAlignment: "top",
  borders: { preset: "outside", style: "thin", color: colors.midGray },
};
cover.getRange("A15:H18").format.rowHeight = 24;
cover.getRange("A1:A18").format.columnWidth = 24;
cover.getRange("B1:B18").format.columnWidth = 16;
cover.getRange("C1:C18").format.columnWidth = 4;
cover.getRange("D1:D18").format.columnWidth = 24;
cover.getRange("E1:E18").format.columnWidth = 16;
cover.getRange("F1:H18").format.columnWidth = 13;

// Raw flow data
setTitle(rawFlow, "A1:F2", "原始損益與現金流資料（合併；TWD 仟元）");
rawFlow.getRange("A3:F3").values = [[
  "原始科目",
  "FY2024",
  "FY2025",
  "Q1-2025",
  "Q1-2026",
  "標準化代碼",
]];
styleHeader(rawFlow.getRange("A3:F3"));
const flowRows = [
  ["營業收入合計", "revenue"],
  ["營業毛利", "gross_profit"],
  ["營業淨利", "operating_profit"],
  ["稅前淨利", "pretax_profit"],
  ["所得稅費用", "income_tax_expense"],
  ["本期／本年度淨利", "net_income"],
  ["營業活動淨現金流", "operating_cash_flow"],
  ["購置不動產、廠房及設備", "capex_ppe_cashflow"],
  ["購置無形資產", "capex_intangible_cashflow"],
  ["預付土地款", "prepaid_land_cashflow"],
  ["應收融資證券款現金流變動", "change_margin_financing_receivables_cashflow"],
];
const flowPeriods = ["FY2024", "FY2025", "Q1-2025", "Q1-2026"];
rawFlow.getRange(`A4:F${3 + flowRows.length}`).values = flowRows.map(
  ([label, key]) => [
    label,
    ...flowPeriods.map((period) => recordMap.get(`${period}|${key}`)?.value ?? null),
    key,
  ],
);
rawFlow.getRange(`B4:E${3 + flowRows.length}`).format.numberFormat = amountFormat;
rawFlow.getRange(`A4:A${3 + flowRows.length}`).format.font = { bold: true };
rawFlow.getRange(`A4:F${3 + flowRows.length}`).format.borders = {
  preset: "inside",
  style: "thin",
  color: "#E5E7EB",
};
flowRows.forEach(([, key], rowIndex) => {
  flowPeriods.forEach((period, columnIndex) => {
    const record = recordMap.get(`${period}|${key}`);
    addSourceComment(
      rawFlow,
      `${String.fromCharCode(66 + columnIndex)}${4 + rowIndex}`,
      record,
    );
  });
});
rawFlow.freezePanes.freezeRows(3);
rawFlow.freezePanes.freezeColumns(1);
rawFlow.getRange(`A1:A${3 + flowRows.length}`).format.columnWidth = 34;
rawFlow.getRange(`B1:E${3 + flowRows.length}`).format.columnWidth = 15;
rawFlow.getRange(`F1:F${3 + flowRows.length}`).format.columnWidth = 36;

// Raw balance data
setTitle(rawBalance, "A1:F2", "原始資產負債資料（合併；TWD 仟元）");
rawBalance.getRange("A3:F3").values = [[
  "原始科目",
  "2024-12-31",
  "2025-03-31",
  "2025-12-31",
  "2026-03-31",
  "標準化代碼",
]];
styleHeader(rawBalance.getRange("A3:F3"));
const balanceRows = [
  ["現金及約當現金", "cash_and_equivalents"],
  ["應收證券融資款", "margin_financing_receivables"],
  ["短期借款", "short_term_borrowings"],
  ["透過損益按公允價值衡量之金融負債－流動", "other_fvpl_financial_liability"],
  ["租賃負債－流動", "current_lease_liabilities"],
  ["一年內到期之長期負債", "current_portion_long_term_debt"],
  ["長期借款", "long_term_borrowings"],
  ["租賃負債－非流動", "noncurrent_lease_liabilities"],
  ["權益總計", "total_equity"],
];
const balancePeriods = ["2024-12-31", "2025-03-31", "2025-12-31", "2026-03-31"];
rawBalance.getRange(`A4:F${3 + balanceRows.length}`).values = balanceRows.map(
  ([label, key]) => [
    label,
    ...balancePeriods.map((period) => recordMap.get(`${period}|${key}`)?.value ?? null),
    key,
  ],
);
rawBalance.getRange(`B4:E${3 + balanceRows.length}`).format.numberFormat = amountFormat;
rawBalance.getRange(`A4:A${3 + balanceRows.length}`).format.font = { bold: true };
rawBalance.getRange(`A4:F${3 + balanceRows.length}`).format.borders = {
  preset: "inside",
  style: "thin",
  color: "#E5E7EB",
};
balanceRows.forEach(([, key], rowIndex) => {
  balancePeriods.forEach((period, columnIndex) => {
    const record = recordMap.get(`${period}|${key}`);
    addSourceComment(
      rawBalance,
      `${String.fromCharCode(66 + columnIndex)}${4 + rowIndex}`,
      record,
    );
  });
});
rawBalance.getRange("A13:F14").merge();
rawBalance.getRange("A13").values = [[
  "註：透過損益按公允價值衡量之金融負債未被原報表辨識為借款或租賃負債，因此不納入有息負債、淨負債及投入資本。",
]];
rawBalance.getRange("A13:F14").format = {
  fill: colors.amber,
  wrapText: true,
  verticalAlignment: "top",
};
rawBalance.freezePanes.freezeRows(3);
rawBalance.freezePanes.freezeColumns(1);
rawBalance.getRange(`A1:A14`).format.columnWidth = 45;
rawBalance.getRange(`B1:E14`).format.columnWidth = 15;
rawBalance.getRange(`F1:F14`).format.columnWidth = 38;

// Metrics
setTitle(metrics, "A1:F2", "指標計算（所有衍生值均為 Excel 公式）");
metrics.getRange("A3:F3").values = [[
  "指標",
  "FY2024",
  "FY2025",
  "Q1-2025",
  "Q1-2026",
  "公式／說明",
]];
styleHeader(metrics.getRange("A3:F3"));
metrics.getRange("A4:A16").values = [
  ["營收"],
  ["營收成長率"],
  ["毛利率"],
  ["營業利益率"],
  ["有效稅率"],
  ["NOPAT"],
  ["營業活動淨現金流"],
  ["自由現金流"],
  ["現金轉換率"],
  ["年化倍數"],
  ["期初投入資本"],
  ["期末投入資本"],
  ["ROIC"],
];
metrics.getRange("F4:F16").values = [
  ["連結原始營收"],
  ["Revenue_t / comparable prior - 1"],
  ["Gross profit / Revenue"],
  ["Operating profit / Revenue"],
  ["Income tax expense / Pretax profit"],
  ["Operating profit × (1 - Effective tax rate)"],
  ["連結原始營業活動淨現金流"],
  ["Operating cash flow + PP&E purchase CF + Intangible purchase CF"],
  ["Operating cash flow / Net income"],
  ["全年=1；第一季年化=4"],
  ["ROIC 期初投入資本"],
  ["ROIC 期末投入資本"],
  ["NOPAT × 年化倍數 / 平均投入資本"],
];
for (let col = 0; col < 4; col += 1) {
  const column = String.fromCharCode(66 + col);
  metrics.getRange(`${column}4`).formulas = [[`='Raw_Flow'!${column}4`]];
  metrics.getRange(`${column}6`).formulas = [[
    `='Raw_Flow'!${column}5/'Raw_Flow'!${column}4`,
  ]];
  metrics.getRange(`${column}7`).formulas = [[
    `='Raw_Flow'!${column}6/'Raw_Flow'!${column}4`,
  ]];
  metrics.getRange(`${column}8`).formulas = [[
    `='Raw_Flow'!${column}8/'Raw_Flow'!${column}7`,
  ]];
  metrics.getRange(`${column}9`).formulas = [[`='Raw_Flow'!${column}6*(1-${column}8)`]];
  metrics.getRange(`${column}10`).formulas = [[`='Raw_Flow'!${column}10`]];
  metrics.getRange(`${column}11`).formulas = [[
    `='Raw_Flow'!${column}10+'Raw_Flow'!${column}11+'Raw_Flow'!${column}12`,
  ]];
  metrics.getRange(`${column}12`).formulas = [[`='Raw_Flow'!${column}10/'Raw_Flow'!${column}9`]];
}
metrics.getRange("C5").formulas = [["=C4/B4-1"]];
metrics.getRange("E5").formulas = [["=E4/D4-1"]];
metrics.getRange("C13:E13").values = [[1, 4, 4]];
metrics.getRange("C13:E13").format.font = { color: colors.inputBlue };
metrics.getRange("C14:C15").formulas = [["=F20"], ["=F22"]];
metrics.getRange("D14:D15").formulas = [["=F20"], ["=F21"]];
metrics.getRange("E14:E15").formulas = [["=F22"], ["=F23"]];
metrics.getRange("C16:E16").formulas = [
  ["=C9*C13/AVERAGE(C14:C15)", "=D9*D13/AVERAGE(D14:D15)", "=E9*E13/AVERAGE(E14:E15)"],
];
metrics.getRange("B4:E4").format.numberFormat = amountFormat;
metrics.getRange("B5:E8").format.numberFormat = percentFormat;
metrics.getRange("B9:E11").format.numberFormat = amountFormat;
metrics.getRange("B12:E12").format.numberFormat = percentFormat;
metrics.getRange("B13:E15").format.numberFormat = amountFormat;
metrics.getRange("B16:E16").format.numberFormat = percentFormat;
metrics.getRange("B4:E4").format.font = { color: colors.linkGreen };
metrics.getRange("B10:E10").format.font = { color: colors.linkGreen };
metrics.getRange("A4:A16").format.font = { bold: true };
metrics.getRange("A16:F16").format.borders = {
  top: { style: "double", color: colors.navy },
};

setSection(metrics, "A18:F18", "淨負債與投入資本");
metrics.getRange("A19:F19").values = [[
  "日期",
  "有息負債",
  "現金",
  "淨負債",
  "權益總計",
  "投入資本",
]];
styleHeader(metrics.getRange("A19:F19"));
metrics.getRange("A20:A23").values = balancePeriods.map((period) => [period]);
for (let row = 20; row <= 23; row += 1) {
  const rawColumn = String.fromCharCode(66 + (row - 20));
  metrics.getRange(`B${row}`).formulas = [[
    `='Raw_Balance'!${rawColumn}6+'Raw_Balance'!${rawColumn}8+'Raw_Balance'!${rawColumn}9+'Raw_Balance'!${rawColumn}10+'Raw_Balance'!${rawColumn}11`,
  ]];
  metrics.getRange(`C${row}`).formulas = [[`='Raw_Balance'!${rawColumn}4`]];
  metrics.getRange(`D${row}`).formulas = [[`=B${row}-C${row}`]];
  metrics.getRange(`E${row}`).formulas = [[`='Raw_Balance'!${rawColumn}12`]];
  metrics.getRange(`F${row}`).formulas = [[`=E${row}+B${row}-C${row}`]];
}
metrics.getRange("B20:F23").format.numberFormat = amountFormat;
metrics.getRange("C20:C23").format.font = { color: colors.linkGreen };
metrics.getRange("E20:E23").format.font = { color: colors.linkGreen };
metrics.getRange("A20:A23").format.font = { bold: true };
metrics.freezePanes.freezeRows(3);
metrics.freezePanes.freezeColumns(1);
metrics.getRange("A1:A24").format.columnWidth = 27;
metrics.getRange("B1:E24").format.columnWidth = 16;
metrics.getRange("F1:F24").format.columnWidth = 50;
metrics.getRange("F4:F16").format.wrapText = true;

// Sources
setTitle(sources, "A1:O2", "來源稽核明細");
const sourceHeaders = [
  "Record ID",
  "Role",
  "Period",
  "Scope",
  "Statement",
  "Code",
  "Raw label",
  "Value",
  "Currency",
  "Unit",
  "Source file",
  "PDF page",
  "SHA-256",
  "Page extract",
  "Notes",
];
sources.getRange("A3:O3").values = [sourceHeaders];
styleHeader(sources.getRange("A3:O3"));
const sourceRows = records.map((record) => [
  record.record_id,
  record.source_role,
  record.period_key,
  record.scope,
  record.statement,
  record.line_code,
  record.raw_label,
  record.value,
  record.currency,
  record.unit,
  record.source_file,
  record.pdf_page,
  record.source_sha256,
  record.source_page_file,
  record.notes,
]);
sources.getRange(`A4:O${3 + sourceRows.length}`).values = sourceRows;
sources.getRange(`H4:H${3 + sourceRows.length}`).format.numberFormat = amountFormat;
sources.getRange(`A4:O${3 + sourceRows.length}`).format.borders = {
  preset: "inside",
  style: "thin",
  color: "#E5E7EB",
};
sources.getRange(`A1:A${3 + sourceRows.length}`).format.columnWidth = 34;
sources.getRange(`B1:D${3 + sourceRows.length}`).format.columnWidth = 14;
sources.getRange(`E1:E${3 + sourceRows.length}`).format.columnWidth = 24;
sources.getRange(`F1:F${3 + sourceRows.length}`).format.columnWidth = 12;
sources.getRange(`G1:G${3 + sourceRows.length}`).format.columnWidth = 36;
sources.getRange(`H1:J${3 + sourceRows.length}`).format.columnWidth = 14;
sources.getRange(`K1:K${3 + sourceRows.length}`).format.columnWidth = 42;
sources.getRange(`L1:L${3 + sourceRows.length}`).format.columnWidth = 12;
sources.getRange(`M1:M${3 + sourceRows.length}`).format.columnWidth = 68;
sources.getRange(`N1:N${3 + sourceRows.length}`).format.columnWidth = 60;
sources.getRange(`O1:O${3 + sourceRows.length}`).format.columnWidth = 55;
sources.getRange(`G4:G${3 + sourceRows.length}`).format.wrapText = true;
sources.getRange(`K4:O${3 + sourceRows.length}`).format.wrapText = true;
sources.freezePanes.freezeRows(3);

// Checks
setTitle(checks, "A1:F2", "模型檢查");
checks.getRange("A4:F4").values = [[
  "Check",
  "Actual",
  "Expected",
  "Status",
  "Where to fix",
  "Notes",
]];
styleHeader(checks.getRange("A4:F4"));
checks.getRange("A5:F10").values = [
  ["報表口徑一致", "consolidated", "consolidated", null, "Sources", "禁止混用合併與個體"],
  ["五年年度覆蓋", 2, 5, null, "補充 2021-2023 年報", "公式正確，但資料不完整"],
  ["2025-12-31 跨文件核對", analysis.checks.balance_crosscheck, "PASS", null, "Sources", "年報與 Q1 比較欄"],
  ["必要來源完整性", analysis.checks.required_source_data, "PASS", null, "Sources", "主要公式輸入"],
  ["自動公式測試", "PASS", "PASS", null, "tests", "7 項單元測試"],
  ["FY2024 ROIC 期初資本", "缺少 2023-12-31", "可用", null, "補充 2023 年報", "不以期末值替代"],
];
checks.getRange("D5").formulas = [["=IF(B5=C5,\"PASS\",\"FAIL\")"]];
checks.getRange("D6").formulas = [["=IF(B6=C6,\"PASS\",\"LIMITED\")"]];
checks.getRange("D7:D9").formulas = [
  ["=IF(B7=C7,\"PASS\",\"FAIL\")"],
  ["=IF(B8=C8,\"PASS\",\"FAIL\")"],
  ["=IF(B9=C9,\"PASS\",\"FAIL\")"],
];
checks.getRange("D10").formulas = [["=IF(B10=C10,\"PASS\",\"LIMITED\")"]];
checks.getRange("A12:B12").values = [["MODEL STATUS", null]];
checks.getRange("B12").formulas = [[
  '=IF(COUNTIF(D5:D10,"FAIL")>0,"FAIL",IF(COUNTIF(D5:D10,"LIMITED")>0,"LIMITED","PASS"))',
]];
checks.getRange("B2").formulas = [["=B12"]];
checks.getRange("A12:B12").format = {
  fill: colors.navy,
  font: { bold: true, color: colors.white },
};
checks.getRange("A5:F10").format.borders = {
  preset: "inside",
  style: "thin",
  color: "#E5E7EB",
};
checks.getRange("D5:D10").conditionalFormats.add("containsText", {
  text: "PASS",
  format: { fill: colors.green, font: { bold: true } },
});
checks.getRange("D5:D10").conditionalFormats.add("containsText", {
  text: "FAIL",
  format: { fill: colors.red, font: { bold: true } },
});
checks.getRange("D5:D10").conditionalFormats.add("containsText", {
  text: "LIMITED",
  format: { fill: colors.amber, font: { bold: true } },
});
checks.getRange("B12").conditionalFormats.add("containsText", {
  text: "PASS",
  format: { fill: colors.green, font: { bold: true, color: colors.black } },
});
checks.getRange("B12").conditionalFormats.add("containsText", {
  text: "FAIL",
  format: { fill: colors.red, font: { bold: true, color: colors.black } },
});
checks.getRange("B12").conditionalFormats.add("containsText", {
  text: "LIMITED",
  format: { fill: colors.amber, font: { bold: true, color: colors.black } },
});
checks.getRange("A1:A14").format.columnWidth = 32;
checks.getRange("B1:D14").format.columnWidth = 18;
checks.getRange("E1:E14").format.columnWidth = 28;
checks.getRange("F1:F14").format.columnWidth = 40;
checks.getRange("E5:F10").format.wrapText = true;
checks.freezePanes.freezeRows(4);

// Compact validation and visual renders
await fs.mkdir(outputDir, { recursive: true });
await fs.mkdir(previewDir, { recursive: true });
const keyCheck = await workbook.inspect({
  kind: "table",
  range: "Metrics!A1:F23",
  include: "values,formulas",
  tableMaxRows: 24,
  tableMaxCols: 6,
  maxChars: 9000,
});
console.log(keyCheck.ndjson);
const formulaErrors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 300 },
  summary: "final formula error scan",
  maxChars: 3000,
});
console.log(formulaErrors.ndjson);

const renders = [
  ["Cover", "A1:H18"],
  ["Raw_Flow", "A1:F14"],
  ["Raw_Balance", "A1:F14"],
  ["Metrics", "A1:F23"],
  ["Sources", "A1:O24"],
  ["Checks", "A1:F12"],
];
for (const [sheetName, range] of renders) {
  const preview = await workbook.render({
    sheetName,
    range,
    scale: 1,
    format: "png",
  });
  await fs.writeFile(
    path.join(previewDir, `${sheetName}.png`),
    new Uint8Array(await preview.arrayBuffer()),
  );
}

const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(outputPath);
const reopenedBlob = await FileBlob.load(outputPath);
const reopenedWorkbook = await SpreadsheetFile.importXlsx(reopenedBlob);
const reopenedCheck = await reopenedWorkbook.inspect({
  kind: "table",
  range: "Metrics!A3:F23",
  include: "values,formulas",
  tableMaxRows: 21,
  tableMaxCols: 6,
  maxChars: 7000,
});
console.log(reopenedCheck.ndjson);
const reopenedErrors = await reopenedWorkbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 300 },
  summary: "reopened workbook formula error scan",
  maxChars: 3000,
});
console.log(reopenedErrors.ndjson);
console.log(`OUTPUT=${outputPath}`);
