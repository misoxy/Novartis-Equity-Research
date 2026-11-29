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
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.95, fontSize: 24, bold: true, color: HEX.navy, fontFace: "Cambria", valign: "middle", align: "left", margin: 0 }, text: "" } },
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
const fair = S.base_value_per_share;
const ret = fair / S.share_price - 1;
const gap = S.share_price - fair;
const pluRange = S.pluvicto_bull_only_value - S.pluvicto_bear_only_value;
const decline = (S.three_brands_2030 - S.three_brands_2035) / 1000;
const bnf = (m) => `$${(m / 1000).toFixed(1)}bn`;

// Slide 1: the view
pres.addSection({ title: "View" });
let s = pres.addSlide({ masterName: "Dark title", sectionTitle: "View" });
s.addText(`Novartis: model view ${S.rating}`, { placeholder: "title" });
s.addText(`Base-case DCF fair value $${fair.toFixed(0)} against a share price of $${S.share_price.toFixed(2)} (27 November 2026)`, { placeholder: "body" });
const darkCard = { fill: HEX.navy2, line: HEX.navy2, color: "FFFFFF", label: "DFE6EF" };
stat(s, 0.7, 3.65, 3.75, pct(ret), "Implied downside to base-case fair value", darkCard);
stat(s, 4.79, 3.65, 3.75, `$${S.bull_value.toFixed(0)}`, "Bull-case value, below the share price", darkCard);
stat(s, 8.88, 3.65, 3.75, `${(S.implied_terminal_growth * 100).toFixed(1)}%`, "Perpetual growth the price implies (base 2.0%)", darkCard);
s.addText(`Bear $${D.scen.Bear.toFixed(0)}  |  Base $${fair.toFixed(0)}  |  Bull $${D.scen.Bull.toFixed(0)}  |  WACC ${(D.wacc.wacc_base * 100).toFixed(2)}%  |  US dollars`,
  { x: 0.7, y: 5.45, w: 11.9, h: 0.4, fontSize: 15, color: "FFFFFF", margin: 0, isTextBox: true, objectName: "scenario line" });
s.addText("Independent research prepared for educational purposes; not personalised investment advice.",
  { x: 0.7, y: 6.35, w: 11.9, h: 0.3, fontSize: 10, color: "A9B9CF", margin: 0, isTextBox: true, objectName: "disclaimer" });
s.addNotes(
  `My model values Novartis at about ${fair.toFixed(0)} dollars a share, against a share price of ${S.share_price.toFixed(0)}. That is roughly ${Math.abs(Math.round(ret * 100))} per cent downside, ` +
  `so on these assumptions the view is ${S.rating}. Even the bull case, at ${S.bull_value.toFixed(0)} dollars, is below the price. ` +
  "I'll explain where the gap comes from, why Pluvicto, the drug I modelled in most detail, doesn't change it, and what would make me revise the view.");

// Slide 2: patent losses and pipeline
pres.addSection({ title: "Portfolio" });
s = pres.addSlide({ masterName: "Content", sectionTitle: "Portfolio" });
s.addText("Pipeline growth falls short of projected patent-related losses", { placeholder: "title" });
const gnames = Object.keys(D.groups);
s.addChart(pres.charts.BAR, gnames.map((g) => ({ name: g, labels: D.years, values: D.groups[g] })),
  { x: 0.6, y: 1.45, w: 7.4, h: 5.15, barDir: "col", barGrouping: "stacked", chartColors: [HEX.navy, HEX.mid, HEX.pale, HEX.light],
    showTitle: true, title: "Group net sales by source, base case ($bn)", showLegend: true, legendPos: "b",
    valGridLine: { color: HEX.grid, size: 0.5 }, catGridLine: { style: "none" }, valAxisMinVal: 0, ...chartText, objectName: "group sales chart" });
s.addText([
  { text: `${bnf(S.three_brands_2030)} to ${bnf(S.three_brands_2035)}`, options: { bold: true, color: HEX.navy, fontSize: 22, breakLine: true } },
  { text: "Kisqali, Cosentyx and Kesimpta sales, 2030 to 2035 (US exclusivity ends 2029 to 2031)", options: { color: HEX.ink2, breakLine: true } },
  { text: " ", options: { fontSize: 8, breakLine: true } },
  { text: `${bnf(S.pipeline_2035_base)}`, options: { bold: true, color: HEX.navy, fontSize: 22, breakLine: true } },
  { text: "Risk-adjusted sales from 13 named pipeline assets by 2035", options: { color: HEX.ink2, breakLine: true } },
  { text: " ", options: { fontSize: 8, breakLine: true } },
  { text: `${bnf(S.sales_2035_base)} vs $${D.consensus_total["2035"].toFixed(0)}bn`, options: { bold: true, color: HEX.navy, fontSize: 22, breakLine: true } },
  { text: "Group sales in 2035: model against published consensus", options: { color: HEX.ink2 } },
], { x: 8.3, y: 1.6, w: 4.4, h: 4.9, fontSize: 13, color: HEX.ink, valign: "top", margin: 0, isTextBox: true, objectName: "portfolio figures" });
s.addNotes(
  `The valuation turns on what happens after 2030. Kisqali, Cosentyx and Kesimpta lose US exclusivity between 2029 and 2031, and in my base case their sales fall by about ${decline.toFixed(0)} billion dollars over five years. ` +
  `I forecast the pipeline asset by asset, using management's peak sales guidance and published approval rates for each phase, and that adds about ${(S.pipeline_2035_base / 1000).toFixed(1)} billion by 2035. ` +
  `So group sales end up near ${(S.sales_2035_base / 1000).toFixed(0)} billion, against consensus of about ${D.consensus_total["2035"].toFixed(0)}. I only count named late-stage assets, so part of that gap is ` +
  "early-stage work and future deals that consensus may include. I wouldn't say consensus is wrong; the gap shows how much the market is paying for assets that aren't visible yet.");

// Slide 3: Pluvicto demand
pres.addSection({ title: "Pluvicto" });
s = pres.addSlide({ masterName: "Content", sectionTitle: "Pluvicto" });
s.addText("Demand is the principal constraint in the base-case Pluvicto forecast", { placeholder: "title" });
s.addChart(pres.charts.BAR, [
  { name: "United States", labels: D.quarters, values: D.q_us },
  { name: "Rest of world", labels: D.quarters, values: D.q_row },
  { name: "Total, split not disclosed", labels: D.quarters, values: D.q_total_only },
], { x: 0.6, y: 1.45, w: 7.2, h: 5.15, barDir: "col", barGrouping: "stacked", chartColors: [HEX.navy, HEX.light, HEX.pale],
  showTitle: true, title: "Pluvicto quarterly net sales, reported ($m)", showLegend: true, legendPos: "b",
  valGridLine: { color: HEX.grid, size: 0.5 }, catGridLine: { style: "none" }, valAxisMaxVal: 800, valAxisMinVal: 0, ...chartText, objectName: "quarterly sales chart" });
s.addText([
  { text: "US sales flat near $0.5bn a quarter since Q4 2025", options: { bold: true, color: HEX.navy, breakLine: true } },
  { text: `Holding 2025 uptake reproduces 2026 sales within ${Math.abs(S.validation_error * 100).toFixed(2)}%. Consistent with a demand plateau, but not proof of it.`, options: { breakLine: true } },
  { text: " ", options: { fontSize: 8, breakLine: true } },
  { text: `Capacity binds only in ${S.treatment_capacity_years_base.join(", ")} in the base case`, options: { bold: true, color: HEX.navy, breakLine: true } },
  { text: "The 250,000-dose figure covers all sites and all radioligand therapies.", options: { breakLine: true } },
  { text: " ", options: { fontSize: 8, breakLine: true } },
  { text: `Base peak ${bnf(S.pluvicto_peak_base)} in ${S.pluvicto_peak_year_base}`, options: { bold: true, color: HEX.navy, breakLine: true } },
  { text: "Management's $5bn+ needs the bull case." },
], { x: 8.2, y: 1.6, w: 4.5, h: 4.9, fontSize: 14, color: HEX.ink, valign: "top", margin: 0, paraSpaceAfter: 2, isTextBox: true, objectName: "pluvicto text" });
s.addNotes(
  "Pluvicto's US sales have been roughly flat at half a billion dollars a quarter since late 2025. My working explanation is that demand levelled off once the March 2025 label expansion had been absorbed. " +
  `If I hold uptake at its 2025 level, the model gets 2026 sales right to within about ${Math.abs(S.validation_error * 100).toFixed(0)} per cent. I'd treat that as a consistency check rather than proof, because I set the assumptions knowing the 2026 numbers, ` +
  "and sales data can't separate demand from pricing, inventory or referral patterns. In the base case, treatment capacity is only the limit in 2027. " +
  `Sales peak at about ${(S.pluvicto_peak_base / 1000).toFixed(1)} billion; management's five billion needs the bull case.`);

// Slide 4: Pluvicto value
s = pres.addSlide({ masterName: "Content", sectionTitle: "Pluvicto" });
s.addText("Pluvicto alone cannot close the modelled valuation gap", { placeholder: "title" });
s.addChart(pres.charts.BAR, [
  { name: "Value per share ($)", labels: ["Pluvicto bear case", "Base case", "Pluvicto bull case", "Share price"],
    values: [D.scen["Pluvicto bear only"], D.scen.Base, D.scen["Pluvicto bull only"], S.share_price] },
], { x: 0.6, y: 1.45, w: 6.3, h: 4.75, barDir: "bar", chartColors: [HEX.light, HEX.navy, HEX.light, HEX.grey],
  showTitle: true, title: "Group value per share, rest of Novartis at base ($)", showLegend: false, showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0",
  valGridLine: { color: HEX.grid, size: 0.5 }, catGridLine: { style: "none" }, valAxisMinVal: 0, valAxisMaxVal: 180, catAxisOrientation: "maxMin", ...chartText, objectName: "pluvicto value chart" });
s.addChart(pres.charts.LINE, [
  { name: "Bear", labels: D.years, values: D.rev.bear },
  { name: "Base", labels: D.years, values: D.rev.base },
  { name: "Bull", labels: D.years, values: D.rev.bull },
  { name: "Management ambition $5bn+", labels: D.years, values: D.years.map(() => 5) },
], { x: 7.1, y: 1.45, w: 5.6, h: 4.75, chartColors: [HEX.light, HEX.navy, HEX.mid, HEX.grey], lineSize: 2.25, lineDataSymbol: "none",
  showTitle: true, title: "Pluvicto net sales by scenario ($bn)", showLegend: true, legendPos: "b",
  valGridLine: { color: HEX.grid, size: 0.5 }, catGridLine: { style: "none" }, valAxisMinVal: 0, ...chartText, objectName: "pluvicto revenue chart" });
s.addText(`Bear to bull moves group value by $${pluRange.toFixed(0)} per share; the gap to the price is $${gap.toFixed(0)}.`,
  { x: 0.6, y: 6.3, w: 12.1, h: 0.4, fontSize: 14, color: HEX.ink, margin: 0, isTextBox: true, objectName: "pluvicto value note" });
s.addNotes(
  `This is the result I find most useful. I reran the whole valuation with Pluvicto on its bear and then its bull assumptions, leaving everything else at base. Group value moves from about ${S.pluvicto_bear_only_value.toFixed(0)} ` +
  `to ${S.pluvicto_bull_only_value.toFixed(0)} dollars, a range of roughly ${pluRange.toFixed(0)}. The gap between my value and the share price is about ${gap.toFixed(0)}. ` +
  "So however Pluvicto turns out, it can't explain the share price on its own. The debate is really about the rest of the portfolio.");

// Slide 5: valuation sensitivity
pres.addSection({ title: "Valuation" });
s = pres.addSlide({ masterName: "Content", sectionTitle: "Valuation" });
s.addText("Valuation remains sensitive to long-term growth and cost of capital", { placeholder: "title" });
s.addChart(pres.charts.BAR, [
  { name: "Value per share ($)", labels: ["Bear", "Base", "Base with 2035 sales at consensus", "Bull", "Share price"],
    values: [D.scen.Bear, D.scen.Base, Math.round(S.consensus_2035_value_per_share * 10) / 10, D.scen.Bull, S.share_price] },
], { x: 0.6, y: 1.45, w: 7.0, h: 5.05, barDir: "bar", chartColors: [HEX.light, HEX.navy, HEX.mid, HEX.light, HEX.grey],
  showTitle: true, title: "Value per share by case ($)", showLegend: false, showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0",
  valGridLine: { color: HEX.grid, size: 0.5 }, catGridLine: { style: "none" }, valAxisMinVal: 0, valAxisMaxVal: 200, catAxisOrientation: "maxMin", ...chartText, objectName: "valuation chart" });
stat(s, 8.0, 1.55, 4.7, `${(S.implied_terminal_growth * 100).toFixed(1)}%`, "Perpetual growth that would justify the price (base 2.0%)");
stat(s, 8.0, 3.3, 4.7, `${(S.implied_wacc * 100).toFixed(1)}%`, `WACC that would justify the price (base ${(D.wacc.wacc_base * 100).toFixed(2)}%)`);
stat(s, 8.0, 5.05, 4.7, `$${S.value_ronic_equal_wacc.toFixed(0)}`, "Base value if new investment earns only the WACC");
s.addNotes(
  `The WACC is ${(D.wacc.wacc_base * 100).toFixed(1)} per cent, which I built without a Bloomberg Terminal from Treasury yields, my own beta regressions and published risk premiums. ` +
  `To get from my value to the price with one change, you'd need about ${(S.implied_terminal_growth * 100).toFixed(0)} per cent growth for ever after 2035, or a discount rate near ${(S.implied_wacc * 100).toFixed(0)} per cent. ` +
  "Those are alternative routes to the price, not a reading of what the market expects. One thing I changed after review: the terminal value now has to fund its growth at a return of 22.5 per cent, " +
  "close to Novartis's own return on capital. The earlier version implied 55 per cent, which I couldn't defend.");

// Slide 6: conditions for revising the view
pres.addSection({ title: "Revisions" });
s = pres.addSlide({ masterName: "Dark title", sectionTitle: "Revisions" });
s.addText("Conditions for revising the investment view", { placeholder: "title" });
s.addText(`Model view ${S.rating}; HOLD at a price between about $${(fair / 1.1).toFixed(0)} and $${(fair / 0.9).toFixed(0)}`, { placeholder: "body" });
const cols = [
  ["Evidence that would raise the value", [
    "Phase III results: abelacimab and ianalumab (2027); 225Ac-PSMA-617 and pelabresib (2028)",
    "Remibrutinib in multiple sclerosis: uptake on top of Kesimpta after the 2027 launch",
    "Sales growth of 5% a year to 2031 and a margin above 40% by 2029",
    "Settlements that delay Kisqali or Kesimpta generics beyond 2031",
  ]],
  ["Main limitations of the model", [
    "Only 13 named pipeline assets are counted",
    "US treatment and site capacities are not disclosed",
    "Brands other than Pluvicto use growth paths, not patient models",
    "Beta and the equity risk premium are estimated with wide ranges",
  ]],
];
cols.forEach((c, i) => {
  const x = 0.7 + i * 6.05;
  s.addShape(pres.shapes.RECTANGLE, { x, y: 3.45, w: 5.85, h: 3.2, fill: { color: HEX.navy2 }, line: { color: HEX.navy2 }, objectName: `${c[0]} card` });
  s.addText(c[0], { x: x + 0.3, y: 3.6, w: 5.25, h: 0.5, fontSize: 18, bold: true, color: "FFFFFF", fontFace: "Cambria", margin: 0, isTextBox: true, objectName: `${c[0]} heading` });
  s.addText(c[1].map((t, j) => ({ text: t, options: { bullet: true, breakLine: j < c[1].length - 1 } })),
    { x: x + 0.3, y: 4.2, w: 5.3, h: 2.35, fontSize: 13, color: "FFFFFF", valign: "top", margin: 0, paraSpaceAfter: 6, isTextBox: true, objectName: `${c[0]} list` });
});
s.addNotes(
  "What would change my mind. Positive Phase III results for abelacimab, ianalumab or the actinium prostate cancer therapy would raise the pipeline value, and so would evidence that Novartis is delivering its 2031 sales guidance. " +
  "The model has clear limits: it only counts named assets, the capacity figures are my estimates, and the discount rate rests on estimated inputs. " +
  "If the share price fell to within about ten per cent of my value, I would move to HOLD.");

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("Saved " + OUT);
})();
