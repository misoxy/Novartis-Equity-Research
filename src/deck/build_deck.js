// Builds report/Novartis_Pitch_Deck.pptx. Run: npm install pptxgenjs && node src/deck/build_deck.js
// data.json is exported from data/processed by the model (see README).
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
  name: "Radioligand Navy",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "0B0B0B", lt1: "FFFFFF", dk2: "0F2747", lt2: "EEF4FD",
    accent1: "2A78D6", accent2: "EB6834", accent3: "1BAF7A", accent4: "EDA100", accent5: "8A8984", accent6: "B7D3F6",
    hlink: "2A78D6", folHlink: "6250D6",
  },
};
const HEX = { navy: "0F2747", navy2: "1B3A66", ice: "EEF4FD", blue: "2A78D6", orange: "EB6834", aqua: "1BAF7A", grey: "8A8984", light: "B7D3F6", ink2: "52514E", grid: "E6E4DE" };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Novartis (NVS): investment pitch";
pres.subject = "Capacity-constrained Pluvicto forecast and DCF valuation";
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: "Dark title",
  background: { color: HEX.navy },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.7, y: 1.1, w: 11.9, h: 1.3, fontSize: 44, bold: true, color: "FFFFFF", fontFace: "Cambria", valign: "top", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.7, y: 2.45, w: 11.9, h: 0.8, fontSize: 20, color: "CADCFC", valign: "top", margin: 0 }, text: "" } },
    { text: { text: "Novartis AG (NYSE: NVS) | Investment pitch | Valuation date 27 November 2026", options: { x: 0.7, y: 6.85, w: 9, h: 0.35, fontSize: 10, color: "CADCFC", margin: 0 } } },
  ],
  slideNumber: { x: 12.3, y: 6.85, w: 0.5, h: 0.35, fontSize: 10, color: "CADCFC" },
});
pres.defineSlideMaster({
  title: "Content",
  background: { color: "FFFFFF" },
  margin: [0.5, 0.6, 0.6, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.95, fontSize: 30, bold: true, color: HEX.navy, fontFace: "Cambria", valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "Novartis AG (NYSE: NVS) | Investment pitch | 27 November 2026", options: { x: 0.6, y: 7.0, w: 8, h: 0.3, fontSize: 10, color: HEX.grey, margin: 0 } } },
  ],
  slideNumber: { x: 12.3, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: HEX.grey },
});

const chartText = { catAxisLabelColor: HEX.ink2, valAxisLabelColor: HEX.ink2, catAxisLabelFontSize: 11, valAxisLabelFontSize: 11,
  catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt", legendFontSize: 11, legendColor: HEX.ink2,
  titleFontFace: "+mn-lt", titleFontSize: 13, titleColor: HEX.navy, dataLabelFontFace: "+mn-lt", dataLabelFontSize: 10, dataLabelColor: "0B0B0B" };

function stat(slide, x, y, w, big, label, opts = {}) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h: 1.55, fill: { color: opts.fill || HEX.ice }, line: { color: opts.fill || HEX.ice }, rectRadius: 0.08, objectName: `card ${label}` });
  slide.addText(big, { x: x + 0.25, y: y + 0.15, w: w - 0.5, h: 0.8, fontSize: 40, bold: true, color: opts.color || HEX.navy, fontFace: "Cambria", margin: 0, isTextBox: true, objectName: `stat ${label}` });
  slide.addText(label, { x: x + 0.25, y: y + 0.95, w: w - 0.5, h: 0.5, fontSize: 13, color: opts.label || HEX.ink2, margin: 0, isTextBox: true, objectName: `label ${label}` });
}

// Slide 1: thesis and recommendation
pres.addSection({ title: "Recommendation" });
let s = pres.addSlide({ masterName: "Dark title", sectionTitle: "Recommendation" });
s.addText([{ text: "Novartis: " }, { text: "SELL", options: { color: HEX.orange } }, { text: `, price target USD ${S.price_target}` }], { placeholder: "title" });
s.addText(`Pluvicto works, but it cannot carry a USD ${S.share_price.toFixed(2)} share price`, { placeholder: "body" });
const darkCard = { fill: HEX.navy2, color: "FFFFFF", label: "CADCFC" };
stat(s, 0.7, 3.65, 3.75, `${Math.round(S.upside_to_target * 100)}%`, `Downside to the USD ${S.price_target} base-case DCF value`, darkCard);
stat(s, 4.79, 3.65, 3.75, `USD ${(S.pluvicto_peak_base / 1000).toFixed(1)} bn`, "Pluvicto peak sales, base case (management: USD 5 bn+)", darkCard);
stat(s, 8.88, 3.65, 3.75, `${(S.implied_terminal_growth * 100).toFixed(1)}%`, "Growth for ever after 2035 that the price implies (base 2.0%)", darkCard);
s.addText(`Bear USD ${D.scen.Bear.toFixed(0)}  |  Base USD ${D.scen.Base.toFixed(0)}  |  Bull USD ${D.scen.Bull.toFixed(0)}  |  WACC ${(D.wacc.wacc_base * 100).toFixed(2)}%`,
  { x: 0.7, y: 5.5, w: 11.9, h: 0.45, fontSize: 16, color: "FFFFFF", margin: 0, isTextBox: true, objectName: "scenario line" });
s.addNotes(
  `Recommendation: SELL, price target USD ${S.price_target}, ${Math.abs(Math.round(S.upside_to_target * 100))}% below the 27 November close of USD ${S.share_price.toFixed(2)}. ` +
  "Pluvicto is a clinical success, but my patient and capacity model puts peak sales at about USD 4 bn, short of management's USD 5 bn+. " +
  "More importantly, Pluvicto is worth about USD 8 a share. The share price depends on replacing about USD 17 bn of sales that Kisqali, Cosentyx and Kesimpta lose after 2030, " +
  "and at USD 154 the market already assumes that replacement succeeds: it implies 3.9% growth for ever after 2035.");

// Slide 2: why now
pres.addSection({ title: "Why now" });
s = pres.addSlide({ masterName: "Content", sectionTitle: "Why now" });
s.addText("US Pluvicto sales have stalled while expectations have not", { placeholder: "title" });
s.addChart(pres.charts.BAR, [
  { name: "United States", labels: D.quarters, values: D.q_us },
  { name: "Rest of world", labels: D.quarters, values: D.q_row },
  { name: "Total (split not disclosed)", labels: D.quarters, values: D.q_total_only },
], { x: 0.6, y: 1.5, w: 7.2, h: 5.1, barDir: "col", barGrouping: "stacked", chartColors: [HEX.blue, HEX.light, "D9D8D3"],
  showTitle: true, title: "Pluvicto quarterly net sales (USD m)", showLegend: true, legendPos: "b",
  valGridLine: { color: HEX.grid, size: 0.5 }, catGridLine: { style: "none" }, valAxisMaxVal: 800, valAxisMinVal: 0, ...chartText, objectName: "quarterly sales chart" });
s.addText([
  { text: "US flat for four quarters", options: { bold: true, color: HEX.navy, breakLine: true } },
  { text: "USD 491-506 m in each quarter from Q4 2025 to Q3 2026, after the pre-taxane label drove 75% US growth in Q4 2025.", options: { breakLine: true } },
  { text: " ", options: { fontSize: 6, breakLine: true } },
  { text: "Manufacturing is not the reason", options: { bold: true, color: HEX.navy, breakLine: true } },
  { text: "More than 250,000 doses of US capacity and >99% on-time delivery. The limit is treatment sites, staff and referrals.", options: { breakLine: true } },
  { text: " ", options: { fontSize: 6, breakLine: true } },
  { text: "Guidance assumes acceleration", options: { bold: true, color: HEX.navy, breakLine: true } },
  { text: "19 Nov 2026: +5% sales CAGR to 2031; Pluvicto among nine assets with USD 3-10 bn potential; USD 5 bn+ peak reiterated by the CEO." },
], { x: 8.2, y: 1.6, w: 4.5, h: 4.9, fontSize: 15, color: "0B0B0B", valign: "top", margin: 0, paraSpaceAfter: 2, isTextBox: true, objectName: "why now text" });
s.addNotes("Why the opportunity exists now. US Pluvicto sales jumped after the March 2025 pre-taxane approval and then went flat at about half a billion dollars a quarter for four quarters. " +
  "Growth since then has come from outside the US. Novartis's own disclosures show manufacturing has plenty of headroom, so the bottleneck is downstream: sites that can give radioligand therapy, nuclear medicine staff and referrals from urologists and oncologists. " +
  "Meanwhile guidance, set on 19 November, still assumes acceleration. That gap between operating data and expectations is the opportunity.");

// Slide 3: clinical evidence
pres.addSection({ title: "Evidence" });
s = pres.addSlide({ masterName: "Content", sectionTitle: "Evidence" });
s.addText("Trials widened the label; adoption now limits growth", { placeholder: "title" });
const trials = [
  ["VISION", "Post-taxane mCRPC", "831 patients", "rPFS HR 0.40", "OS 15.3 vs 11.3 months (HR 0.62)", "FDA Mar 2022"],
  ["PSMAfore", "Pre-taxane mCRPC", "468 patients", "rPFS HR 0.41", "Final OS HR 0.91, not significant (60% crossover)", "FDA Mar 2025"],
  ["PSMAddition", "Hormone-sensitive (mHSPC)", "1,144 patients", "rPFS HR 0.72", "OS HR 0.80, immature", "FDA Jul 2026"],
];
trials.forEach((t, i) => {
  const x = 0.6 + i * 4.1;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.55, w: 3.85, h: 3.05, fill: { color: HEX.ice }, line: { color: HEX.ice }, rectRadius: 0.08, objectName: `${t[0]} card` });
  s.addText([
    { text: t[0], options: { fontSize: 22, bold: true, color: HEX.navy, fontFace: "Cambria", breakLine: true } },
    { text: t[1], options: { fontSize: 14, color: HEX.ink2, breakLine: true } },
    { text: " ", options: { fontSize: 6, breakLine: true } },
    { text: t[3], options: { fontSize: 24, bold: true, color: HEX.blue, breakLine: true } },
    { text: t[2], options: { fontSize: 14, breakLine: true } },
    { text: t[4], options: { fontSize: 14, breakLine: true } },
    { text: t[5], options: { fontSize: 14, color: HEX.ink2 } },
  ], { x: x + 0.25, y: 1.7, w: 3.35, h: 2.8, valign: "top", margin: 0, isTextBox: true, objectName: `${t[0]} text` });
});
const funnel = [[`${D.elig_mcrpc_2027.toLocaleString("en-US")}`, "eligible US mCRPC patients, 2027E"], [`${D.elig_mhspc_2027.toLocaleString("en-US")}`, "eligible US mHSPC patients, 2027E"], ["3.6 / 4.5", "doses per mCRPC / mHSPC patient (real-world median 3-4)"]];
funnel.forEach((f, i) => {
  const x = 0.6 + i * 4.1;
  s.addText([{ text: f[0], options: { fontSize: 30, bold: true, color: HEX.navy, fontFace: "Cambria", breakLine: true } }, { text: f[1], options: { fontSize: 13, color: HEX.ink2 } }],
    { x, y: 4.9, w: 3.85, h: 1.2, valign: "top", margin: 0, isTextBox: true, objectName: `funnel ${i}` });
});
s.addText("A hazard ratio of 0.72 is a 28% lower rate of progression or death; it is not 28% more revenue or uptake.", { x: 0.6, y: 6.25, w: 12.1, h: 0.4, fontSize: 13, italic: true, color: HEX.ink2, margin: 0, isTextBox: true, objectName: "hr note" });
s.addNotes("Clinical evidence. Each pivotal trial moved Pluvicto into an earlier and larger population. VISION showed a survival benefit in the last line. PSMAfore doubled progression-free survival before chemotherapy, but final survival was not significant because most control patients crossed over. " +
  "PSMAddition cut the risk of progression by 28% in hormone-sensitive disease, the biggest population, approved in July 2026. The key point for investors: a hazard ratio is not a revenue forecast. In mHSPC, Pluvicto is added to drugs urologists already use, needs a PSMA scan and a nuclear medicine referral, so adoption is the swing factor.");

// Slide 4: forecast
pres.addSection({ title: "Forecast" });
s = pres.addSlide({ masterName: "Content", sectionTitle: "Forecast" });
s.addText("Treatment capacity caps Pluvicto near USD 4 bn", { placeholder: "title" });
s.addChart(pres.charts.LINE, [
  { name: "Dose demand", labels: D.years, values: D.demand },
  { name: "Treatment capacity", labels: D.years, values: D.treat },
  { name: "Manufacturing capacity", labels: D.years, values: D.mfg },
], { x: 0.6, y: 1.5, w: 6.1, h: 4.4, chartColors: [HEX.orange, HEX.grey, HEX.aqua], lineSize: 2.5, lineDataSymbol: "none",
  showTitle: true, title: "US doses a year, base case (thousands)", showLegend: true, legendPos: "b",
  valGridLine: { color: HEX.grid, size: 0.5 }, catGridLine: { style: "none" }, valAxisMinVal: 0, ...chartText, objectName: "capacity chart" });
const flat5 = D.years.map(() => 5);
s.addChart(pres.charts.LINE, [
  { name: "Bear", labels: D.years, values: D.rev.bear },
  { name: "Base", labels: D.years, values: D.rev.base },
  { name: "Bull", labels: D.years, values: D.rev.bull },
  { name: "Management USD 5 bn+", labels: D.years, values: flat5 },
], { x: 6.9, y: 1.5, w: 5.8, h: 4.4, chartColors: [HEX.grey, HEX.blue, HEX.orange, "0B0B0B"], lineSize: 2.5, lineDataSymbol: "none",
  showTitle: true, title: "Pluvicto revenue by scenario (USD bn)", showLegend: true, legendPos: "b",
  valGridLine: { color: HEX.grid, size: 0.5 }, catGridLine: { style: "none" }, valAxisMinVal: 0, ...chartText, objectName: "revenue scenarios chart" });
s.addText([
  { text: "USD 5 bn in 2031 needs about ", options: {} },
  { text: `${D.req_us_2031.toLocaleString("en-US")} US doses`, options: { bold: true, color: HEX.navy } },
  { text: ` a year; the base case delivers about ${D.base_us_2031.toLocaleString("en-US")}. Validation: calibrated on FY2025, the model predicts 9M 2026 US sales within 5%.` },
], { x: 0.6, y: 6.1, w: 12.1, h: 0.6, fontSize: 14, color: "0B0B0B", margin: 0, valign: "top", isTextBox: true, objectName: "five bn note" });
s.addNotes("The forecast. I count eligible patients line by line, removing anyone treated in mHSPC from the later mCRPC pool so nobody is counted twice, turn patients into doses, then cap delivered doses at the lower of treatment capacity and manufacturing capacity. " +
  "Manufacturing never binds; treatment capacity binds as the mHSPC launch adds demand. The base case peaks at about USD 4.1 bn in 2032. Management's USD 5 bn needs roughly 85,000 US doses a year by 2031 against 68,000 in my base case. Only the bull case, with faster site growth and 35% mHSPC uptake, gets there.");

// Slide 5: valuation
pres.addSection({ title: "Valuation" });
s = pres.addSlide({ masterName: "Content", sectionTitle: "Valuation" });
s.addText(`Base value USD ${S.price_target}; only the bull case reaches the price`, { placeholder: "title" });
s.addChart(pres.charts.BAR, [
  { name: "Value per share (USD)", labels: ["Bear", "Pluvicto bear only", "Base", "Pluvicto bull only", "Bull", "Share price"],
    values: [D.scen.Bear, D.scen["Pluvicto bear only"], D.scen.Base, D.scen["Pluvicto bull only"], D.scen.Bull, S.share_price] },
], { x: 0.6, y: 1.5, w: 7.0, h: 5.0, barDir: "bar", chartColors: [HEX.light, HEX.light, HEX.blue, HEX.light, HEX.light, HEX.orange],
  showTitle: true, title: "Value per share by scenario (USD)", showLegend: false, showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0",
  valGridLine: { color: HEX.grid, size: 0.5 }, catGridLine: { style: "none" }, valAxisMinVal: 0, valAxisMaxVal: 200, catAxisOrientation: "maxMin", ...chartText, objectName: "valuation chart" });
stat(s, 8.0, 1.6, 4.7, `${(S.implied_terminal_growth * 100).toFixed(1)}%`, "Terminal growth the price implies (base 2.0%)");
stat(s, 8.0, 3.35, 4.7, `${S.implied_pipeline_multiple.toFixed(1)}x`, "Pipeline needed versus base risk-adjusted path");
stat(s, 8.0, 5.1, 4.7, `USD ${S.pluvicto_value_per_share.toFixed(0)}`, "Pluvicto value per share (7% of base value)");
s.addNotes(`Valuation. WACC is ${(D.wacc.wacc_base * 100).toFixed(2)}%, built without Bloomberg from the Treasury curve, my own beta regressions and peer betas, Damodaran and Kroll risk premiums and AA bond yields. ` +
  "The base DCF gives USD 115. The bear case is 69 and the bull case 163; only the bull case clears the share price. Changing Pluvicto alone from bear to bull moves value by about ten dollars. " +
  "The reverse DCF says the price needs 3.9% growth for ever after 2035, or a pipeline 2.7 times my risk-adjusted path. So the stock is a bet on the pipeline replacing the patent cliff, not on Pluvicto.");

// Slide 6: risks and catalysts
pres.addSection({ title: "Risks" });
s = pres.addSlide({ masterName: "Dark title", sectionTitle: "Risks" });
s.addText("What would change our mind", { placeholder: "title" });
s.addText("Recommendation: SELL, price target USD " + S.price_target, { placeholder: "body" });
const cols = [
  ["Catalysts to watch", [
    "Q4 2026 and 2027 quarters: US Pluvicto above USD 0.65 bn a quarter would break the plateau",
    "mHSPC uptake above 15% of eligible patients after one year",
    "PSMAddition final overall survival (2027-28)",
    "Competing PSMA RLT approvals; Denton site on time in 2028",
  ]],
  ["Risks to the SELL call", [
    "Pipeline: 35+ readouts to 2031; two or three large wins close much of the gap",
    "Faster site growth unlocks the USD 7 bn bull path for Pluvicto",
    "Buybacks or acquisitions bridge the post-2030 cliff",
    "Model limit: treatment capacity is inferred from the sales plateau",
  ]],
];
cols.forEach((c, i) => {
  const x = 0.7 + i * 6.05;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 3.45, w: 5.85, h: 3.2, fill: { color: HEX.navy2 }, line: { color: HEX.navy2 }, rectRadius: 0.08, objectName: `${c[0]} card` });
  s.addText(c[0], { x: x + 0.3, y: 3.6, w: 5.25, h: 0.5, fontSize: 20, bold: true, color: "FFFFFF", fontFace: "Cambria", margin: 0, isTextBox: true, objectName: `${c[0]} heading` });
  s.addText(c[1].map((t, j) => ({ text: t, options: { bullet: true, breakLine: j < c[1].length - 1 } })),
    { x: x + 0.3, y: 4.2, w: 5.3, h: 2.35, fontSize: 14, color: "FFFFFF", valign: "top", margin: 0, paraSpaceAfter: 6, isTextBox: true, objectName: `${c[0]} list` });
});
s.addNotes("What would change my mind. I would turn more positive if US Pluvicto sales break clearly above 0.65 billion a quarter in 2027, if mHSPC uptake passes 15% in its first year, or if late-stage readouts lift the risk-adjusted pipeline well above USD 16 bn by 2035. " +
  "The main risks to the call are pipeline success, faster treatment-site growth and capital allocation. The model's main limit is that treatment capacity is inferred from the sales plateau rather than disclosed. Recommendation: SELL, target USD 115.");

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("Saved " + OUT);
})();
