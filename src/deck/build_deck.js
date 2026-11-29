// Builds report/Novartis_Pitch_Deck.pptx. Run: npm install pptxgenjs && node src/deck/build_deck.js
// data.json is written by src/build_outputs.py.
const pptxgen = require("pptxgenjs");
const fs = require("fs");
const path = require("path");
// Optional: theme helper from the pptx toolkit. Without it the deck still builds with the same colours.
let applyTheme = async () => {};
try { ({ applyTheme } = require(process.env.APPLY_THEME_JS || "./apply_theme.js")); } catch (e) { /* not available */ }

const D = JSON.parse(fs.readFileSync(path.join(__dirname, "data.json"), "utf8"));
const S = D.summary;
const OUT = path.join(__dirname, "..", "..", "report", "Novartis_Pitch_Deck.pptx");

const THEME = {
  name: "Research Navy",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1A1F2B", lt1: "FFFFFF", dk2: "1F3A5F", lt2: "F4F6F9",
    accent1: "1F3A5F", accent2: "5B7AA0", accent3: "A9B9CF", accent4: "DFE6EF", accent5: "5A6475", accent6: "8A94A3",
    hlink: "1F3A5F", folHlink: "5B7AA0",
  },
};
const HEX = { navy: "1F3A5F", navy2: "2C4A72", ice: "F4F6F9", mid: "5B7AA0", light: "A9B9CF", pale: "DFE6EF", grey: "8A94A3", ink: "1A1F2B", ink2: "5A6475", grid: "EEF1F5" };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Novartis Equity Research";
pres.author = "Novartis Equity Research";
pres.company = "Novartis Equity Research";
pres.subject = "Pluvicto forecast with capacity limits, group forecast and DCF valuation";
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: "Dark title",
  background: { color: HEX.navy },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.7, y: 1.1, w: 11.9, h: 1.3, fontSize: 44, bold: true, color: "FFFFFF", fontFace: "Cambria", valign: "top", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.7, y: 2.45, w: 11.9, h: 0.8, fontSize: 20, color: "CADCFC", valign: "top", margin: 0 }, text: "" } },
    { text: { text: "Novartis Equity Research | Novartis AG (NYSE: NVS) | Share price date 27 November 2026", options: { x: 0.7, y: 6.85, w: 9, h: 0.35, fontSize: 10, color: "CADCFC", margin: 0 } } },
  ],
  slideNumber: { x: 12.3, y: 6.85, w: 0.5, h: 0.35, fontSize: 10, color: "CADCFC" },
});
pres.defineSlideMaster({
  title: "Content",
  background: { color: "FFFFFF" },
  margin: [0.5, 0.6, 0.6, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.95, fontSize: 30, bold: true, color: HEX.navy, fontFace: "Cambria", valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "Novartis Equity Research | Novartis AG (NYSE: NVS) | 27 November 2026", options: { x: 0.6, y: 7.0, w: 8, h: 0.3, fontSize: 10, color: HEX.grey, margin: 0 } } },
  ],
  slideNumber: { x: 12.3, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: HEX.grey },
});

const chartText = { catAxisLabelColor: HEX.ink2, valAxisLabelColor: HEX.ink2, catAxisLabelFontSize: 11, valAxisLabelFontSize: 11,
  catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt", legendFontSize: 11, legendColor: HEX.ink2,
  titleFontFace: "+mn-lt", titleFontSize: 13, titleColor: HEX.navy, dataLabelFontFace: "+mn-lt", dataLabelFontSize: 10, dataLabelColor: HEX.ink };

function stat(slide, x, y, w, big, label, opts = {}) {
  slide.addShape(pres.shapes.RECTANGLE, { x, y, w, h: 1.55, fill: { color: opts.fill || HEX.ice }, line: { color: opts.line || "DDE2E9", width: 0.75 }, objectName: `card ${label}` });
  slide.addText(big, { x: x + 0.25, y: y + 0.15, w: w - 0.5, h: 0.8, fontSize: 36, bold: true, color: opts.color || HEX.navy, fontFace: "Cambria", margin: 0, isTextBox: true, objectName: `stat ${label}` });
  slide.addText(label, { x: x + 0.25, y: y + 0.95, w: w - 0.5, h: 0.5, fontSize: 13, color: opts.label || HEX.ink2, margin: 0, isTextBox: true, objectName: `label ${label}` });
}

const pct = (v) => `${v >= 0 ? "+" : ""}${Math.round(v * 100)}%`;
const ret = S.base_value_per_share / S.share_price - 1;
const pluRange = S.pluvicto_bull_only_value - S.pluvicto_bear_only_value;

// Slide 1: recommendation
pres.addSection({ title: "Recommendation" });
let s = pres.addSlide({ masterName: "Dark title", sectionTitle: "Recommendation" });
s.addText(`Novartis: ${S.rating}`, { placeholder: "title" });
s.addText(`DCF value USD ${S.base_value_per_share.toFixed(0)} against a share price of USD ${S.share_price.toFixed(2)}`, { placeholder: "body" });
const darkCard = { fill: HEX.navy2, line: HEX.navy2, color: "FFFFFF", label: "DFE6EF" };
stat(s, 0.7, 3.65, 3.75, pct(ret), "Return to our base-case DCF value", darkCard);
stat(s, 4.79, 3.65, 3.75, `USD ${S.bull_value.toFixed(0)}`, "Bull-case value, still below the share price", darkCard);
stat(s, 8.88, 3.65, 3.75, `${(S.implied_terminal_growth * 100).toFixed(1)}%`, "Annual growth after 2035 that the price implies (base 2.0%)", darkCard);
s.addText(`Bear USD ${D.scen.Bear.toFixed(0)}  |  Base USD ${D.scen.Base.toFixed(0)}  |  Bull USD ${D.scen.Bull.toFixed(0)}  |  WACC ${(D.wacc.wacc_base * 100).toFixed(2)}%`,
  { x: 0.7, y: 5.5, w: 11.9, h: 0.45, fontSize: 16, color: "FFFFFF", margin: 0, isTextBox: true, objectName: "scenario line" });
s.addNotes(
  `Recommendation: ${S.rating}. Our base-case DCF value is USD ${S.base_value_per_share.toFixed(0)}, ${Math.abs(Math.round(ret * 100))}% below the 27 November close of USD ${S.share_price.toFixed(2)}, ` +
  `and the price is above even our bull case of USD ${S.bull_value.toFixed(0)}. The valuation turns on what Novartis earns after Kisqali, Cosentyx and Kesimpta lose US exclusivity between 2029 and 2031. ` +
  `Pluvicto is a successful drug, but moving it from our bear to our bull case changes group value by only about USD ${pluRange.toFixed(0)} per share.`);

// Slide 2: the exclusivity cliff
pres.addSection({ title: "Thesis" });
s = pres.addSlide({ masterName: "Content", sectionTitle: "Thesis" });
s.addText("The pipeline does not replace the 2029-31 losses", { placeholder: "title" });
const gnames = Object.keys(D.groups);
s.addChart(pres.charts.BAR, gnames.map((g) => ({ name: g, labels: D.years, values: D.groups[g] })),
  { x: 0.6, y: 1.5, w: 7.4, h: 5.1, barDir: "col", barGrouping: "stacked", chartColors: [HEX.navy, HEX.mid, HEX.pale, HEX.light],
    showTitle: true, title: "Group net sales by source, base case (USD bn)", showLegend: true, legendPos: "b",
    valGridLine: { color: HEX.grid, size: 0.5 }, catGridLine: { style: "none" }, valAxisMinVal: 0, ...chartText, objectName: "group sales chart" });
s.addText([
  { text: "Exclusivity losses", options: { bold: true, color: HEX.navy, breakLine: true } },
  { text: "Cosentyx (US 2029), Kisqali and Kesimpta (US 2031), per the 2025 Form 20-F.", options: { breakLine: true } },
  { text: " ", options: { fontSize: 6, breakLine: true } },
  { text: "Named pipeline", options: { bold: true, color: HEX.navy, breakLine: true } },
  { text: `Ten late-stage assets with multi-billion guidance plus remibrutinib in MS: USD ${(S.pipeline_2035_base / 1000).toFixed(1)} bn of risk-adjusted sales by 2035 (BIO approval odds).`, options: { breakLine: true } },
  { text: " ", options: { fontSize: 6, breakLine: true } },
  { text: "Against consensus", options: { bold: true, color: HEX.navy, breakLine: true } },
  { text: `Our 2035 sales are USD ${(S.sales_2035_base / 1000).toFixed(0)} bn against USD ${D.consensus_total["2035"].toFixed(0)} bn in Bloomberg consensus; 2030 is close (USD ${Object.values(D.groups).reduce((a, v) => a + v[4], 0).toFixed(0)} bn against ${D.consensus_total["2030"].toFixed(0)} bn).` },
], { x: 8.3, y: 1.6, w: 4.4, h: 4.9, fontSize: 14, color: HEX.ink, valign: "top", margin: 0, paraSpaceAfter: 2, isTextBox: true, objectName: "cliff text" });
s.addNotes("The thesis. Novartis's three largest growth brands lose US exclusivity between 2029 and 2031. We forecast the pipeline asset by asset: management's peak sales guidance, reading multi-billion as two billion dollars, times the published probability of approval for each phase and disease area. " +
  `That gives about ${(S.pipeline_2035_base / 1000).toFixed(1)} billion dollars of risk-adjusted sales by 2035, which does not replace the loss. We are close to consensus in 2030 and well below it in 2035; the difference is assets without guidance and future deals, which we leave to terminal growth.`);

// Slide 3: Pluvicto demand and capacity
pres.addSection({ title: "Pluvicto" });
s = pres.addSlide({ masterName: "Content", sectionTitle: "Pluvicto" });
s.addText("US Pluvicto sales have plateaued on demand", { placeholder: "title" });
s.addChart(pres.charts.BAR, [
  { name: "United States", labels: D.quarters, values: D.q_us },
  { name: "Rest of world", labels: D.quarters, values: D.q_row },
  { name: "Total (split not disclosed)", labels: D.quarters, values: D.q_total_only },
], { x: 0.6, y: 1.5, w: 7.2, h: 5.1, barDir: "col", barGrouping: "stacked", chartColors: [HEX.navy, HEX.light, HEX.pale],
  showTitle: true, title: "Pluvicto quarterly net sales (USD m)", showLegend: true, legendPos: "b",
  valGridLine: { color: HEX.grid, size: 0.5 }, catGridLine: { style: "none" }, valAxisMaxVal: 800, valAxisMinVal: 0, ...chartText, objectName: "quarterly sales chart" });
s.addText([
  { text: "Demand explains 2026", options: { bold: true, color: HEX.navy, breakLine: true } },
  { text: `Uptake held at its 2025 level predicts 9M 2026 US sales within ${Math.abs(S.validation_error * 100).toFixed(2)}%. The test is a consistency check: inputs were set with 2026 known.`, options: { breakLine: true } },
  { text: " ", options: { fontSize: 6, breakLine: true } },
  { text: "Capacity binds briefly", options: { bold: true, color: HEX.navy, breakLine: true } },
  { text: "US treatment capacity binds only in 2027 in the base case. The 250,000-dose figure is Novartis's global capacity for all RLTs, not US Pluvicto capacity.", options: { breakLine: true } },
  { text: " ", options: { fontSize: 6, breakLine: true } },
  { text: "USD 5 bn needs the bull case", options: { bold: true, color: HEX.navy, breakLine: true } },
  { text: `Base peak USD ${(S.pluvicto_peak_base / 1000).toFixed(1)} bn in ${S.pluvicto_peak_year_base}. In the bull case the global network becomes the limit from ${S.manufacturing_years_bull[0]}.` },
], { x: 8.2, y: 1.6, w: 4.5, h: 4.9, fontSize: 14, color: HEX.ink, valign: "top", margin: 0, paraSpaceAfter: 2, isTextBox: true, objectName: "pluvicto text" });
s.addNotes("Pluvicto. US sales jumped after the March 2025 pre-taxane approval and have been flat at about half a billion dollars a quarter since. Holding the 2025 uptake rate on a pool that stopped growing reproduces 2026 sales closely, so we read the plateau as demand rather than a capacity ceiling. " +
  "In our base case US treatment capacity binds only in 2027, when the mHSPC launch adds demand. Novartis's 250,000-dose figure covers its whole global network and every radioligand therapy, so we compare it with global Pluvicto demand. Management's five billion requires our bull case, and there the network itself becomes the limit after 2030 unless Novartis adds more than the two announced US sites.");

// Slide 4: Pluvicto value
s = pres.addSlide({ masterName: "Content", sectionTitle: "Pluvicto" });
s.addText(`Pluvicto moves group value by USD ${pluRange.toFixed(0)} per share`, { placeholder: "title" });
s.addChart(pres.charts.BAR, [
  { name: "Value per share (USD)", labels: ["Pluvicto bear case", "Base case", "Pluvicto bull case", "Share price"],
    values: [D.scen["Pluvicto bear only"], D.scen.Base, D.scen["Pluvicto bull only"], S.share_price] },
], { x: 0.6, y: 1.5, w: 6.3, h: 4.7, barDir: "bar", chartColors: [HEX.light, HEX.navy, HEX.light, HEX.grey],
  showTitle: true, title: "Group value per share, rest of Novartis at base (USD)", showLegend: false, showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0",
  valGridLine: { color: HEX.grid, size: 0.5 }, catGridLine: { style: "none" }, valAxisMinVal: 0, valAxisMaxVal: 180, catAxisOrientation: "maxMin", ...chartText, objectName: "pluvicto value chart" });
s.addChart(pres.charts.LINE, [
  { name: "Bear", labels: D.years, values: D.rev.bear },
  { name: "Base", labels: D.years, values: D.rev.base },
  { name: "Bull", labels: D.years, values: D.rev.bull },
  { name: "Management USD 5 bn+", labels: D.years, values: D.years.map(() => 5) },
], { x: 7.1, y: 1.5, w: 5.6, h: 4.7, chartColors: [HEX.light, HEX.navy, HEX.mid, HEX.grey], lineSize: 2.25, lineDataSymbol: "none",
  showTitle: true, title: "Pluvicto net sales by scenario (USD bn)", showLegend: true, legendPos: "b",
  valGridLine: { color: HEX.grid, size: 0.5 }, catGridLine: { style: "none" }, valAxisMinVal: 0, ...chartText, objectName: "pluvicto revenue chart" });
s.addText(`Pluvicto is worth about USD ${S.pluvicto_value_per_share.toFixed(0)} per share (${Math.round(S.pluvicto_share_of_value * 100)}% of base value). Peak sales range from USD ${D.peaks["Pluvicto bear only"]} bn to USD ${D.peaks["Pluvicto bull only"]} bn.`,
  { x: 0.6, y: 6.3, w: 12.1, h: 0.45, fontSize: 14, color: HEX.ink, margin: 0, isTextBox: true, objectName: "pluvicto value note" });
s.addNotes(`This is the central result of the Pluvicto work. We rerun the whole model with Pluvicto on its bear or bull inputs and everything else at base. Group value moves from USD ${S.pluvicto_bear_only_value.toFixed(0)} to USD ${S.pluvicto_bull_only_value.toFixed(0)}, ` +
  `a range of about USD ${pluRange.toFixed(0)}, against a gap of USD ${(S.share_price - S.base_value_per_share).toFixed(0)} between our value and the price. However good Pluvicto turns out to be, it cannot explain the share price.`);

// Slide 5: valuation
pres.addSection({ title: "Valuation" });
s = pres.addSlide({ masterName: "Content", sectionTitle: "Valuation" });
s.addText(`The price needs ${(S.implied_terminal_growth * 100).toFixed(1)}% growth or a ${(S.implied_wacc * 100).toFixed(1)}% WACC`, { placeholder: "title" });
s.addChart(pres.charts.BAR, [
  { name: "Value per share (USD)", labels: ["Bear", "Base", "Base with 2035 sales at consensus", "Bull", "Share price"],
    values: [D.scen.Bear, D.scen.Base, Math.round(S.consensus_2035_value_per_share * 10) / 10, D.scen.Bull, S.share_price] },
], { x: 0.6, y: 1.5, w: 7.0, h: 5.0, barDir: "bar", chartColors: [HEX.light, HEX.navy, HEX.mid, HEX.light, HEX.grey],
  showTitle: true, title: "Value per share by case (USD)", showLegend: false, showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0",
  valGridLine: { color: HEX.grid, size: 0.5 }, catGridLine: { style: "none" }, valAxisMinVal: 0, valAxisMaxVal: 200, catAxisOrientation: "maxMin", ...chartText, objectName: "valuation chart" });
stat(s, 8.0, 1.6, 4.7, `${(S.implied_terminal_growth * 100).toFixed(1)}%`, "Terminal growth the price implies (base 2.0%)");
stat(s, 8.0, 3.35, 4.7, `${(S.implied_wacc * 100).toFixed(1)}%`, `WACC the price implies (ours ${(D.wacc.wacc_base * 100).toFixed(2)}%)`);
stat(s, 8.0, 5.1, 4.7, `USD ${S.consensus_2035_value_per_share.toFixed(0)}`, "Value with 2035 sales at consensus");
s.addNotes(`Valuation. WACC is ${(D.wacc.wacc_base * 100).toFixed(2)}%, built without Bloomberg. Cash flows are discounted to the 30 September balance sheet date and the equity value is carried forward to 27 November. ` +
  `The base case gives USD ${S.base_value_per_share.toFixed(0)}, the bear case ${S.bear_value.toFixed(0)} and the bull case ${S.bull_value.toFixed(0)}. To justify the price with our cash flows you need ${(S.implied_terminal_growth * 100).toFixed(1)}% growth for ever after 2035, ` +
  `or a ${(S.implied_wacc * 100).toFixed(1)}% discount rate, barely above the yield on AA corporate bonds. Even if 2035 sales reach consensus, the value is USD ${S.consensus_2035_value_per_share.toFixed(0)}.`);

// Slide 6: risks and catalysts
pres.addSection({ title: "Risks" });
s = pres.addSlide({ masterName: "Dark title", sectionTitle: "Risks" });
s.addText("What would change our view", { placeholder: "title" });
s.addText(`${S.rating}: DCF value USD ${S.base_value_per_share.toFixed(0)}; HOLD at a price between about USD ${(S.base_value_per_share / 1.1).toFixed(0)} and USD ${(S.base_value_per_share / 0.9).toFixed(0)}`, { placeholder: "body" });
const cols = [
  ["Catalysts", [
    "Phase III: abelacimab SPAF and ianalumab in SLE and ITP (2027); 225Ac-PSMA-617 and pelabresib MANIFEST-3 (2028)",
    "Remibrutinib in relapsing MS: US approval expected 2027",
    "Delivery of the +5% sales CAGR to 2031 and a 40%+ margin by 2029",
    "Kisqali and Kesimpta settlement terms; Pluvicto mHSPC uptake",
  ]],
  ["Risks to the view", [
    `Pipeline success: the price needs about ${S.implied_pipeline_multiple.toFixed(1)} times our named-asset pipeline`,
    "Assets without guidance, Phase I projects and acquisitions close part of the gap to consensus",
    `A lower discount rate: the price fits our cash flows at ${(S.implied_wacc * 100).toFixed(1)}%`,
    "Later generic or biosimilar entry than the 20-F dates",
  ]],
];
cols.forEach((c, i) => {
  const x = 0.7 + i * 6.05;
  s.addShape(pres.shapes.RECTANGLE, { x, y: 3.45, w: 5.85, h: 3.2, fill: { color: HEX.navy2 }, line: { color: HEX.navy2 }, objectName: `${c[0]} card` });
  s.addText(c[0], { x: x + 0.3, y: 3.6, w: 5.25, h: 0.5, fontSize: 20, bold: true, color: "FFFFFF", fontFace: "Cambria", margin: 0, isTextBox: true, objectName: `${c[0]} heading` });
  s.addText(c[1].map((t, j) => ({ text: t, options: { bullet: true, breakLine: j < c[1].length - 1 } })),
    { x: x + 0.3, y: 4.2, w: 5.3, h: 2.35, fontSize: 13, color: "FFFFFF", valign: "top", margin: 0, paraSpaceAfter: 6, isTextBox: true, objectName: `${c[0]} list` });
});
s.addNotes("What would change our view. Positive Phase III results for abelacimab, ianalumab or the actinium prostate cancer therapy would raise our pipeline value. Delivery of the 2031 guidance would show the cliff is being absorbed. " +
  "The main risks to the call are pipeline success, unmodelled assets and deals, and a lower discount rate. The main model limits are that US treatment capacity and site-level manufacturing capacity are not disclosed.");

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("Saved " + OUT);
})();
