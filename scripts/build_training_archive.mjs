import fs from "node:fs/promises";
import path from "node:path";
import { SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const root = path.resolve(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1")), "..");
const dataDir = path.join(root, "training_data");
const fitData = JSON.parse(await fs.readFile(path.join(dataDir, "fit_analysis.json"), "utf8"));

const dailyReadiness = [
  ["2026-06-29", 27, 60, 56, 262, ""],
  ["2026-06-30", 27, 54, 65, 344, ""],
  ["2026-07-01", 27, 54, 76, 304, "2×25min @ 91% FTP"],
  ["2026-07-02", 27, 55, 66, 349, ""],
  ["2026-07-03", 27, 53, 63, 325, ""],
  ["2026-07-04", 27, null, 39, null, "2×20min @ 99% FTP；RHR/睡眠缺失"],
  ["2026-07-05", 27, 55, 74, 368, "180min LSD"],
  ["2026-07-06", 28, 49, 95, 312, ""],
  ["2026-07-07", 28, 50, 104, 313, ""],
  ["2026-07-08", 28, 50, 77, 334, "2×25min @ 94% FTP"],
  ["2026-07-09", 28, 50, 87, 345, ""],
  ["2026-07-10", 28, 52, 76, 261, "通勤66min"],
  ["2026-07-11", 28, 51, 83, 291, "通勤56min＋2×20min @ 99% FTP"],
  ["2026-07-12", 28, 54, 71, 270, ""],
  ["2026-07-13", 29, 53, 92, 342, "通勤65min"],
  ["2026-07-14", 29, 52, 65, 377, "2×25min @ 94% FTP"],
  ["2026-07-15", 29, 57, 63, 416, "240min LSD"],
  ["2026-07-16", 29, 56, 49, 365, "通勤79min；长骑后HRV低点"],
  ["2026-07-17", 29, 52, 88, 351, "通勤73min"],
  ["2026-07-18", 29, 48, 90, 349, "户外轻松骑100min"],
  ["2026-07-19", 29, 50, 93, 510, "2×20min @ 99% FTP"],
  ["2026-07-20", 30, 55, 93, 272, "通勤66min"],
  ["2026-07-21", 30, 62, 81, 353, "通勤66min；RHR单日高点"],
  ["2026-07-22", 30, 55, 86, 415, "通勤65min"],
  ["2026-07-23", 30, 55, 114, 336, "通勤68min"],
  ["2026-07-24", 30, 54, 96, 424, "通勤64min"],
  ["2026-07-25", 30, 52, 78, 524, "20min FTP测试"],
  ["2026-07-26", 30, 48, 94, 533, "240min LSD @ 105W"],
];

const manualActivities = [
  ["2026-07-10", 28, "commute", "通勤", 66, 16.5, null, null, 107, null, null, null, "README.md", "仅有平均心率", "工作日通勤"],
  ["2026-07-11", 28, "commute", "通勤", 56, 13.6, null, null, 122, null, null, null, "README.md", "仅有平均心率", "与阈值课同日"],
  ["2026-07-13", 29, "commute", "通勤", 65, 19.0, null, null, 125, null, null, null, "README.md", "仅有平均心率", ""],
  ["2026-07-16", 29, "commute", "通勤", 79, 21.0, null, null, 130, null, null, null, "README.md", "仅有平均心率", "4小时LSD次日"],
  ["2026-07-17", 29, "commute", "通勤", 73, 21.0, null, null, 130, null, null, null, "README.md", "仅有平均心率", ""],
  ["2026-07-18", 29, "outdoor_easy", "户外轻松骑", 100, 22.5, null, null, 98, null, null, null, "README.md", "仅有平均心率", "恢复性质"],
  ["2026-07-20", 30, "commute", "通勤", 66, 19.0, null, null, 124, null, null, null, "README.md", "仅有平均心率", ""],
  ["2026-07-21", 30, "commute", "通勤", 66, 19.0, null, null, 119, null, null, null, "README.md", "仅有平均心率", ""],
  ["2026-07-22", 30, "commute", "通勤", 65, 19.0, null, null, 122, null, null, null, "README.md", "截图分段数据", ""],
  ["2026-07-23", 30, "commute", "通勤", 68, 19.0, null, null, 122, null, null, null, "README.md", "仅有平均心率", ""],
  ["2026-07-24", 30, "commute", "通勤", 64, 19.0, null, null, 122, null, null, null, "README.md", "仅有平均心率", "测试前最后一次通勤"],
];

function fitActivityRow(activity) {
  const s = activity.session;
  const analysis = activity.analysis ?? {};
  let ftp = activity.ftp_reference_w;
  let quality = "FIT原始心率";
  let notes = "";

  if (activity.activity_type === "ftp_test") {
    ftp = 175;
    const b = analysis.best_20m;
    notes = `20min ${b.avg_power_w}W；估算FTP ${analysis.estimated_ftp_w}W；前/后10min ${analysis.first_10m.avg_power_w}/${analysis.second_10m.avg_power_w}W（${analysis.second_half_power_change_pct}%）；热身未保存`;
  } else if (activity.activity_type === "lsd") {
    const a = analysis;
    quality = activity.date === "2026-07-26"
      ? "前20min心率带异常；趋势分析从20min后开始"
      : "趋势分析从20min后开始；极值谨慎使用";
    notes = `20min后有效均值 ${a.valid_segment.avg_power_w}W/${a.valid_segment.avg_hr_bpm}bpm/${a.valid_segment.avg_cadence_rpm}rpm；前后半程HR ${a.first_half.avg_hr_bpm}/${a.second_half.avg_hr_bpm}；解耦 ${a.power_hr_decoupling_pct}%`;
  } else {
    const intervals = analysis.work_intervals ?? [];
    if (intervals.length) {
      notes = intervals
        .map((x) => `第${x.interval_no}组 ${x.avg_power_w}W/${x.avg_hr_bpm}bpm/${x.avg_cadence_rpm}rpm`)
        .join("；");
    }
  }

  return [
    activity.date,
    activity.week,
    activity.activity_type,
    activity.activity_type === "ftp_test" ? "FTP测试" : activity.activity_type === "lsd" ? "LSD" : activity.activity_type === "sweet_spot" ? "甜点区" : "阈值",
    Math.round((s.timer_s / 60) * 10) / 10,
    s.distance_km,
    s.avg_power_w,
    s.np_w,
    s.avg_hr_bpm_raw,
    s.max_hr_bpm_raw,
    s.avg_cadence_rpm,
    ftp,
    activity.file,
    quality,
    notes,
  ];
}

const activities = [
  ...fitData.activities.map(fitActivityRow),
  ...manualActivities,
].sort((a, b) => a[0].localeCompare(b[0]) || a[2].localeCompare(b[2]));

const intervals = [];
for (const activity of fitData.activities) {
  const ftp = activity.activity_type === "ftp_test" ? 175 : activity.ftp_reference_w;
  const source = activity.file;
  const analysis = activity.analysis ?? {};
  if (analysis.work_intervals) {
    for (const x of analysis.work_intervals) {
      intervals.push([
        activity.date,
        activity.week,
        activity.activity_type,
        `工作组${x.interval_no}`,
        x.duration_s / 60,
        x.start_min,
        x.end_min,
        x.avg_power_w,
        ftp ? x.avg_power_w / ftp : null,
        x.avg_hr_bpm,
        x.max_hr_bpm,
        x.avg_cadence_rpm,
        x.last_5m_power_w,
        x.last_5m_hr_bpm,
        x.last_5m_cadence_rpm,
        "有效",
        source,
      ]);
    }
  }
  if (analysis.blocks_5m) {
    for (const x of analysis.blocks_5m) {
      intervals.push([
        activity.date,
        activity.week,
        "ftp_test",
        `${x.start_min}-${x.end_min}min`,
        x.duration_s / 60,
        x.start_min,
        x.end_min,
        x.avg_power_w,
        x.avg_power_w / 175,
        x.avg_hr_bpm,
        x.max_hr_bpm,
        x.avg_cadence_rpm,
        null,
        null,
        null,
        "有效；热身不在FIT内",
        source,
      ]);
    }
  }
  if (analysis.first_half && analysis.second_half) {
    const halves = [
      ["20min后前半程", analysis.first_half],
      ["20min后后半程", analysis.second_half],
    ];
    for (const [label, x] of halves) {
      intervals.push([
        activity.date,
        activity.week,
        "lsd",
        label,
        x.duration_s / 60,
        null,
        null,
        x.avg_power_w,
        x.avg_power_w / ftp,
        x.avg_hr_bpm,
        x.max_hr_bpm,
        x.avg_cadence_rpm,
        null,
        null,
        null,
        activity.date === "2026-07-26" ? "前20min心率异常已排除" : "从20min后分析",
        source,
      ]);
    }
  }
}
intervals.sort((a, b) => {
  const dateOrder = a[0].localeCompare(b[0]);
  if (dateOrder) return dateOrder;
  const aStart = Number.isFinite(a[5]) ? a[5] : (String(a[3]).includes("前半程") ? 0 : 1);
  const bStart = Number.isFinite(b[5]) ? b[5] : (String(b[3]).includes("前半程") ? 0 : 1);
  return aStart - bStart;
});

function csvEscape(value) {
  if (value === null || value === undefined) return "";
  const text = String(value);
  return /[",\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}

async function writeCsv(filename, headers, rows) {
  const content = [headers, ...rows]
    .map((row) => row.map(csvEscape).join(","))
    .join("\n");
  await fs.writeFile(path.join(dataDir, filename), `\uFEFF${content}\n`, "utf8");
}

const activityHeaders = [
  "date", "week", "activity_type", "activity_name", "duration_min", "distance_km",
  "avg_power_w", "np_w", "avg_hr_bpm_raw", "max_hr_bpm_raw", "avg_cadence_rpm",
  "ftp_reference_w", "source_file", "hr_data_quality", "notes",
];
const intervalHeaders = [
  "date", "week", "activity_type", "segment", "duration_min", "start_min", "end_min",
  "avg_power_w", "pct_ftp", "avg_hr_bpm", "max_hr_bpm", "avg_cadence_rpm",
  "last_5m_power_w", "last_5m_hr_bpm", "last_5m_cadence_rpm", "data_quality", "source_file",
];
const readinessHeaders = ["date", "week", "rhr_bpm", "hrv_ms", "sleep_min", "activity_note"];

await fs.mkdir(dataDir, { recursive: true });
await writeCsv("activities.csv", activityHeaders, activities);
await writeCsv("intervals.csv", intervalHeaders, intervals);
await writeCsv("daily_readiness.csv", readinessHeaders, dailyReadiness);

function average(values) {
  const valid = values.filter((value) => typeof value === "number");
  return valid.length ? valid.reduce((sum, value) => sum + value, 0) / valid.length : null;
}

const weeklyNotes = {
  27: "完整执行3节骑行台；早期短通勤未记录，实际总量高于表内。",
  28: "因工作未做周末LSD；形成被动减负。早期短通勤记录不完整。",
  29: "峰值周；7天连续骑行，4小时LSD后HRV短暂降至49，随后恢复。",
  30: "以强度减量为主；5次低强度通勤后FTP测试，周日完成4小时105W。",
};

const weeklySummary = [27, 28, 29, 30].map((week) => {
  const weekActivities = activities.filter((row) => row[1] === week);
  const totalMin = weekActivities.reduce((sum, row) => sum + (row[4] ?? 0), 0);
  const indoorMin = weekActivities
    .filter((row) => !["commute", "outdoor_easy"].includes(row[2]))
    .reduce((sum, row) => sum + (row[4] ?? 0), 0);
  const lowExternalMin = totalMin - indoorMin;
  const tss = weekActivities
    .filter((row) => row[7] && row[11])
    .reduce((sum, row) => sum + (row[4] / 60) * (row[7] / row[11]) ** 2 * 100, 0);
  const readiness = dailyReadiness.filter((row) => row[1] === week);
  return [
    week,
    Math.round((totalMin / 60) * 100) / 100,
    Math.round((indoorMin / 60) * 100) / 100,
    Math.round((lowExternalMin / 60) * 100) / 100,
    Math.round(tss * 10) / 10,
    Math.round(average(readiness.map((row) => row[2])) * 10) / 10,
    Math.round(average(readiness.map((row) => row[3])) * 10) / 10,
    Math.round((average(readiness.map((row) => row[4])) / 60) * 100) / 100,
    weeklyNotes[week],
  ];
});
await writeCsv(
  "weekly_summary.csv",
  ["week", "recorded_hours", "structured_indoor_hours", "commute_outdoor_hours", "indoor_est_tss", "avg_rhr_bpm", "avg_hrv_ms", "avg_sleep_hours", "notes"],
  weeklySummary,
);

const workbook = Workbook.create();
workbook.comments.setSelf({ displayName: "User" });
const summary = workbook.worksheets.add("Summary");
const activitySheet = workbook.worksheets.add("Activities");
const intervalSheet = workbook.worksheets.add("Intervals");
const readinessSheet = workbook.worksheets.add("Readiness");
const methodSheet = workbook.worksheets.add("Methodology");

for (const sheet of [summary, activitySheet, intervalSheet, readinessSheet, methodSheet]) {
  sheet.showGridLines = false;
}

function styleHeader(range) {
  range.format = {
    fill: "#1F4E78",
    font: { bold: true, color: "#FFFFFF" },
    verticalAlignment: "center",
    wrapText: true,
    borders: { preset: "outside", style: "thin", color: "#9EADBA" },
  };
}

activitySheet.getRangeByIndexes(0, 0, 1, activityHeaders.length).values = [activityHeaders];
activitySheet.getRangeByIndexes(1, 0, activities.length, activityHeaders.length).values = activities.map((row) => [
  new Date(`${row[0]}T00:00:00`), ...row.slice(1),
]);
activitySheet.getRange("P1:Q1").values = [["IF", "estimated_tss"]];
activitySheet.getRange("P2").formulas = [["=IF(OR(H2=\"\",L2=\"\"),\"\",H2/L2)"]];
activitySheet.getRange(`P2:P${activities.length + 1}`).fillDown();
activitySheet.getRange("Q2").formulas = [["=IF(OR(P2=\"\",E2=\"\"),\"\",E2/60*P2^2*100)"]];
activitySheet.getRange(`Q2:Q${activities.length + 1}`).fillDown();
styleHeader(activitySheet.getRange("A1:Q1"));
activitySheet.freezePanes.freezeRows(1);
activitySheet.getRange(`A2:A${activities.length + 1}`).format.numberFormat = "yyyy-mm-dd";
activitySheet.getRange(`E2:F${activities.length + 1}`).format.numberFormat = "0.0";
activitySheet.getRange(`G2:L${activities.length + 1}`).format.numberFormat = "0.0";
activitySheet.getRange(`P2:P${activities.length + 1}`).format.numberFormat = "0.00";
activitySheet.getRange(`Q2:Q${activities.length + 1}`).format.numberFormat = "0.0";
activitySheet.getRange("A:Q").format.autofitColumns();
activitySheet.getRange("M:O").format.columnWidth = 28;
activitySheet.getRange("N:O").format.wrapText = true;
activitySheet.tables.add(`A1:Q${activities.length + 1}`, true, "ActivitiesTable").style = "TableStyleMedium2";

intervalSheet.getRangeByIndexes(0, 0, 1, intervalHeaders.length).values = [intervalHeaders];
intervalSheet.getRangeByIndexes(1, 0, intervals.length, intervalHeaders.length).values = intervals.map((row) => [
  new Date(`${row[0]}T00:00:00`), ...row.slice(1),
]);
styleHeader(intervalSheet.getRange(`A1:Q1`));
intervalSheet.freezePanes.freezeRows(1);
intervalSheet.getRange(`A2:A${intervals.length + 1}`).format.numberFormat = "yyyy-mm-dd";
intervalSheet.getRange(`E2:H${intervals.length + 1}`).format.numberFormat = "0.0";
intervalSheet.getRange(`I2:I${intervals.length + 1}`).format.numberFormat = "0.0%";
intervalSheet.getRange(`J2:O${intervals.length + 1}`).format.numberFormat = "0.0";
intervalSheet.getRange("A:Q").format.autofitColumns();
intervalSheet.getRange("P:Q").format.columnWidth = 28;
intervalSheet.getRange("P:Q").format.wrapText = true;
intervalSheet.tables.add(`A1:Q${intervals.length + 1}`, true, "IntervalsTable").style = "TableStyleMedium4";

readinessSheet.getRange("A1:G1").values = [["date", "week", "rhr_bpm", "hrv_ms", "sleep_min", "sleep_hours", "activity_note"]];
readinessSheet.getRangeByIndexes(1, 0, dailyReadiness.length, 5).values = dailyReadiness.map((row) => [
  new Date(`${row[0]}T00:00:00`), row[1], row[2], row[3], row[4],
]);
readinessSheet.getRangeByIndexes(1, 6, dailyReadiness.length, 1).values = dailyReadiness.map((row) => [row[5]]);
readinessSheet.getRange("F2").formulas = [["=IF(E2=\"\",\"\",E2/60)"]];
readinessSheet.getRange(`F2:F${dailyReadiness.length + 1}`).fillDown();
styleHeader(readinessSheet.getRange("A1:G1"));
readinessSheet.freezePanes.freezeRows(1);
readinessSheet.getRange(`A2:A${dailyReadiness.length + 1}`).format.numberFormat = "yyyy-mm-dd";
readinessSheet.getRange(`F2:F${dailyReadiness.length + 1}`).format.numberFormat = "0.00";
readinessSheet.getRange("A:G").format.autofitColumns();
readinessSheet.getRange("G:G").format.columnWidth = 30;
readinessSheet.getRange("G:G").format.wrapText = true;
readinessSheet.getRange(`F2:F${dailyReadiness.length + 1}`).conditionalFormats.add("cellIs", {
  operator: "lessThan",
  formula: 7,
  format: { fill: "#FCE8E6", font: { color: "#B91C1C" } },
});
readinessSheet.tables.add(`A1:G${dailyReadiness.length + 1}`, true, "ReadinessTable").style = "TableStyleMedium2";

summary.getRange("A1:J1").merge();
summary.getRange("A1").values = [["27–30周 3+1训练周期归档"]];
summary.getRange("A1:J1").format = {
  fill: "#0F3557",
  font: { bold: true, color: "#FFFFFF", size: 18 },
  horizontalAlignment: "center",
  verticalAlignment: "center",
};
summary.getRange("A1:J1").format.rowHeight = 32;
summary.getRange("A3:B7").values = [
  ["指标", "数值"],
  ["起始FTP (W)", 162],
  ["结束FTP (W)", 175],
  ["FTP提升 (W)", null],
  ["FTP提升 (%)", null],
];
summary.getRange("B6").formulas = [["=B5-B4"]];
summary.getRange("B7").formulas = [["=B6/B4"]];
summary.getRange("D3:E7").values = [
  ["指标", "数值"],
  ["体重 (kg)", 56],
  ["起始 W/kg", null],
  ["结束 W/kg", null],
  ["测试20min功率 (W)", 184.4],
];
summary.getRange("E5").formulas = [["=B4/E4"]];
summary.getRange("E6").formulas = [["=B5/E4"]];
styleHeader(summary.getRange("A3:B3"));
styleHeader(summary.getRange("D3:E3"));
summary.getRange("A4:B7").format = { fill: "#EAF2F8", borders: { preset: "outside", style: "thin", color: "#B8C7D1" } };
summary.getRange("D4:E7").format = { fill: "#E8F5E9", borders: { preset: "outside", style: "thin", color: "#B8C7D1" } };
summary.getRange("B7").format.numberFormat = "0.0%";
summary.getRange("E5:E6").format.numberFormat = "0.00";

summary.getRange("A9:J9").merge();
summary.getRange("A9").values = [["每周负荷与恢复"]];
summary.getRange("A9:J9").format = { fill: "#D9EAF7", font: { bold: true, color: "#163B5C" } };
summary.getRange("A10:J10").values = [[
  "week", "phase", "recorded_hours", "structured_hours", "commute_outdoor_hours",
  "indoor_est_tss", "avg_rhr", "avg_hrv", "avg_sleep_h", "notes",
]];
styleHeader(summary.getRange("A10:J10"));
summary.getRange("A11:A14").values = [[27], [28], [29], [30]];
summary.getRange("B11:B14").values = [["负荷1"], ["受工作影响/被动减负"], ["峰值负荷"], ["减量＋测试"]];
for (let row = 11; row <= 14; row += 1) {
  summary.getRange(`C${row}`).formulas = [[`=SUMIF('Activities'!$B$2:$B$100,A${row},'Activities'!$E$2:$E$100)/60`]];
  summary.getRange(`D${row}`).formulas = [[`=SUMIFS('Activities'!$E$2:$E$100,'Activities'!$B$2:$B$100,A${row},'Activities'!$C$2:$C$100,"<>commute",'Activities'!$C$2:$C$100,"<>outdoor_easy")/60`]];
  summary.getRange(`E${row}`).formulas = [[`=C${row}-D${row}`]];
  summary.getRange(`F${row}`).formulas = [[`=SUMIF('Activities'!$B$2:$B$100,A${row},'Activities'!$Q$2:$Q$100)`]];
  summary.getRange(`G${row}`).formulas = [[`=AVERAGEIF('Readiness'!$B$2:$B$100,A${row},'Readiness'!$C$2:$C$100)`]];
  summary.getRange(`H${row}`).formulas = [[`=AVERAGEIF('Readiness'!$B$2:$B$100,A${row},'Readiness'!$D$2:$D$100)`]];
  summary.getRange(`I${row}`).formulas = [[`=AVERAGEIF('Readiness'!$B$2:$B$100,A${row},'Readiness'!$F$2:$F$100)`]];
}
summary.getRange("J11:J14").values = [[weeklyNotes[27]], [weeklyNotes[28]], [weeklyNotes[29]], [weeklyNotes[30]]];
summary.getRange("C11:I14").format.numberFormat = "0.0";
summary.getRange("J11:J14").format.wrapText = true;
summary.getRange("J:J").format.columnWidth = 42;
summary.getRange("A10:J14").format.borders = { preset: "outside", style: "thin", color: "#B8C7D1" };

summary.getRange("A17:F17").merge();
summary.getRange("A17").values = [["同功率LSD趋势（从20分钟后开始计算）"]];
summary.getRange("A17:F17").format = { fill: "#D9EAD3", font: { bold: true, color: "#274E13" } };
summary.getRange("A18:F21").values = [
  ["date", "duration_h", "valid_avg_power_w", "valid_avg_hr_bpm", "decoupling_pct", "quality_note"],
  [new Date("2026-07-05T00:00:00"), 3.0, 104.5, 141.5, 0.0598, "原始HR极值谨慎使用"],
  [new Date("2026-07-15T00:00:00"), 4.0, 104.9, 139.0, 0.0542, "20min后心率稳定"],
  [new Date("2026-07-26T00:00:00"), 4.0, 104.6, 132.4, 0.0510, "前20min心率带异常已排除"],
];
styleHeader(summary.getRange("A18:F18"));
summary.getRange("A19:A21").format.numberFormat = "yyyy-mm-dd";
summary.getRange("B19:D21").format.numberFormat = "0.0";
summary.getRange("E19:E21").format.numberFormat = "0.0%";
summary.getRange("F19:F21").format.wrapText = true;

summary.getRange("A24:J24").merge();
summary.getRange("A24").values = [["关键结论"]];
summary.getRange("A24:J24").format = { fill: "#FCE5CD", font: { bold: true, color: "#7F3F00" } };
summary.getRange("A25:J30").merge(true);
summary.getRange("A25:A30").values = [
  ["1. FTP由162W提升至175W（+8.0%），功率体重比由2.89提升至3.13 W/kg。"],
  ["2. 甜点区从约147W提高到154W，同时第二组心率与踏频表现改善；但第28/29周组间恢复长于计划，比较时需注明。"],
  ["3. 阈值课第28周第二组后段掉功率/踏频，第29周已恢复稳定，是阈值耐力改善的直接证据。"],
  ["4. 三次LSD约105W下，有效平均心率141.5→139.0→132.4，解耦5.98%→5.42%→5.10%，耐力效率明显改善。"],
  ["5. 第30周主要是强度减量而非时长减量；低强度通勤与补足睡眠仍使测试状态良好。"],
  ["6. 下周期以FTP175W为训练基准；LSD先维持100–109W，避免立即用65%新FTP完成4小时。"],
];
summary.getRange("A25:J30").format = { wrapText: true, verticalAlignment: "center", fill: "#FFF8F0" };
summary.getRange("A25:J30").format.rowHeight = 30;

summary.getRange("A33:D37").formulas = [
  ["=\"周次\"", "=\"已记录时长\"", "=\"结构化训练\"", "=\"通勤/户外\""],
  ["=A11", "=C11", "=D11", "=E11"],
  ["=A12", "=C12", "=D12", "=E12"],
  ["=A13", "=C13", "=D13", "=E13"],
  ["=A14", "=C14", "=D14", "=E14"],
];
summary.getRange("A33:D37").format = { font: { color: "#FFFFFF" } };
summary.getRange("A33:D37").format.rowHeight = 1;
const volumeChart = summary.charts.add("bar", summary.getRange("A33:D37"));
volumeChart.title = "每周已记录骑行时长";
volumeChart.hasLegend = true;
volumeChart.yAxis = { numberFormatCode: "0.0" };
volumeChart.setPosition("K3", "R16");
summary.getRange("L:O").format.columnWidth = 12;

summary.getRange("A:J").format.autofitColumns();
summary.getRange("A:A").format.columnWidth = 15;
summary.getRange("B:B").format.columnWidth = 23;
summary.freezePanes.freezeRows(1);

methodSheet.getRange("A1:D1").values = [["item", "rule", "reason", "source"]];
methodSheet.getRange("A2:D9").values = [
  ["FIT timezone", "日期以人工训练日志确认值为准", "部分FIT时间戳与文件名/本地日期不一致", "README.md"],
  ["Power/NP", "活动级指标读取FIT；区间NP按30秒滚动四次方均值重算", "保留可审计方法", "bike_inside/*.fit"],
  ["eTSS", "hours × (NP/FTP)^2 × 100", "仅估算有功率活动；FTP测试热身缺失", "Activities!P:Q"],
  ["LSD HR", "统一从第20分钟后分析，并比较等长前后半程", "减少热身心率滞后及心率带接触异常影响", "Intervals / fit_analysis.json"],
  ["2026-07-26 HR", "前约15分钟出现150–166bpm尖峰/掉点，但功率约105W、踏频约81rpm稳定；前20分钟判为无效", "功率和踏频不支持真实强度突然升高", "30周_07-26_60%.fit"],
  ["Commute", "无功率时只记录时间、距离、平均心率", "不能可靠估算TSS或心率区间分布", "README.md"],
  ["Missing commute", "第27周及第28周部分<40min通勤未完整记录", "周总时长为已记录下限", "用户补充"],
  ["FTP", "20min均功率×0.95；本次184.4W→175W", "配速不均，175W作为暂定训练FTP", "30周_07-25_ftp测试.fit"],
];
styleHeader(methodSheet.getRange("A1:D1"));
methodSheet.getRange("A:D").format.autofitColumns();
methodSheet.getRange("B:D").format.columnWidth = 42;
methodSheet.getRange("A:D").format.wrapText = true;
methodSheet.freezePanes.freezeRows(1);

const inspect = await workbook.inspect({
  kind: "table",
  range: "Summary!A1:J30",
  include: "values,formulas",
  tableMaxRows: 30,
  tableMaxCols: 10,
  maxChars: 12000,
});
console.log(inspect.ndjson);

const errors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 100 },
  summary: "final formula error scan",
});
console.log(errors.ndjson);

const previewDir = path.join(root, ".artifact_work", "previews");
await fs.mkdir(previewDir, { recursive: true });
for (const sheetName of ["Summary", "Activities", "Intervals", "Readiness", "Methodology"]) {
  const preview = await workbook.render({ sheetName, autoCrop: "all", scale: 1, format: "png" });
  await fs.writeFile(
    path.join(previewDir, `${sheetName}.png`),
    new Uint8Array(await preview.arrayBuffer()),
  );
}

const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(path.join(dataDir, "training_archive.xlsx"));
console.log(`Saved ${path.join(dataDir, "training_archive.xlsx")}`);
