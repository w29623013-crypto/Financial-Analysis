import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const workbookPath = path.join(
  root,
  "companies",
  "3706_神達",
  "outputs",
  "3706_神達_財報研究明細.xlsx",
);
const blob = await FileBlob.load(workbookPath);
const workbook = await SpreadsheetFile.importXlsx(blob);

const results = [];
for (const [sheetId, range, label] of [
  ["Cover", "A4:E18", "cover outputs"],
  ["Diagnostics", "A4:D20", "generic diagnostics"],
  ["Financials", "A3:G17", "five-year financial formulas"],
  ["Balance", "A3:H17", "debt and invested capital"],
  ["DCF", "A4:G28", "DCF forecast and bridge"],
  ["Reverse_DCF", "A4:G52", "reverse DCF"],
  ["Scenarios", "A4:D26", "scenario outputs"],
  ["Sensitivity", "A4:F9", "sensitivity matrix"],
  ["Peer_Comps", "A4:G11", "peer valuation"],
  ["Checks", "A4:G19", "model checks"],
]) {
  const result = await workbook.inspect({
    kind: "table",
    sheetId,
    range,
    include: "values,formulas",
    tableMaxRows: 60,
    tableMaxCols: 12,
    maxChars: 12000,
    summary: label,
  });
  results.push(`# ${label}\n${result.ndjson}`);
}

const errors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!",
  options: { useRegex: true, maxResults: 500 },
  summary: "final formula error scan",
  maxChars: 12000,
});
results.push(`# formula errors\n${errors.ndjson}`);

const formulaScan = await workbook.inspect({
  kind: "formula",
  sheetId: "DCF",
  range: "B21:B28",
  options: { maxResults: 50 },
  maxChars: 5000,
  summary: "DCF bridge formulas",
});
results.push(`# DCF bridge formulas\n${formulaScan.ndjson}`);

const outputPath = `${workbookPath}.verify.ndjson`;
await fs.writeFile(outputPath, results.join("\n\n"), "utf8");
console.log(errors.ndjson);
console.log(outputPath);
