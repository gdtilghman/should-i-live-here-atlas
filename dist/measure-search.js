// Shared vocabulary for the Atlas picker and MCP. Keep this module DOM-free.
(function (root) {
  "use strict";
  const SYNONYM_GROUPS = [
    {
      words: ['cost of living', 'living costs', 'affordability', 'housing cost', 'housing costs', 'cost'],
      keys: ['community:median-rent', 'community:median-home-value'],
      proxy: true,
    },
    {
      words: ['home value', 'home values', 'home price', 'home prices', 'house price', 'house prices'],
      keys: ['community:median-home-value'],
      proxy: true,
    },
    { words: ['owner cost burden', 'owner housing cost burden'], keys: ['community:owner-cost-burden'], proxy: false },
    { words: ['rent burden'], keys: ['community:rent-burden'], proxy: false },
    { words: ['rent'], keys: ['community:median-rent'], proxy: true },
    { words: ['snap stores', 'snap store density', 'snap retailers', 'snap authorized stores', 'snap stores per 1000'], keys: ['food:snap-stores-per-1000'], proxy: false },
    { words: ['housing insecurity', 'housing insecure', 'housing instability'], keys: ['places:housing-insecurity'], proxy: false },
    { words: ['transportation insecurity', 'unreliable transportation', 'lack of reliable transportation', 'transportation barriers'], keys: ['places:unreliable-transportation'], proxy: false },
    { words: ['utility shutoff threat', 'utility shutoff threats', 'utility shut off threat', 'threat of utility shutoff', 'utility disconnection threats'], keys: ['places:utility-shutoff-threat'], proxy: false },
    { words: ['housing vacancy', 'housing vacancy rate', 'vacancy rate', 'vacant housing units'], keys: ['community:housing-vacancy'], proxy: false },
    { words: ['poverty', 'poverty rate', 'below the poverty line'], keys: ['community:poverty-rate'], proxy: false },
    { words: ['median property taxes', 'median property tax', 'property tax bill', 'annual property taxes', 'real estate taxes paid'], keys: ['community:median-property-tax'], proxy: false },
    { words: ['property tax rate', 'effective property tax rate', 'property taxes as a percentage of home value'], keys: ['community:property-tax-share'], proxy: true },
    { words: ['property taxes', 'property tax', 'real estate taxes'], keys: ['community:median-property-tax', 'community:property-tax-share'], proxy: false },
    { words: ['grocery', 'grocery stores', 'grocery store density'], keys: ['food:grocery-stores-per-1000'], proxy: false },
    { words: ['grocery access', 'supermarket access', 'low grocery access'], keys: ['food:low-grocery-access'], proxy: false },
    { words: ['nearest supermarket', 'nearest grocery store'], keys: ['food:low-grocery-access'], proxy: true },
    { words: ['food desert', 'food deserts'], keys: ['food:low-income-low-access'], proxy: true },
    { words: ['low income low access', 'low-income low-access', 'lila'], keys: ['food:low-income-low-access'], proxy: false },
    { words: ['adult food insecurity', 'food insecurity'], keys: ['places:food-insecurity'], proxy: false },
    { words: ['income', 'median household income', 'median income', 'household income'], keys: ['community:median-household-income'], proxy: false },
    { words: ['residential units', 'housing units', 'total housing units'], keys: ['community:housing-units'], proxy: false },
    { words: ['food access', 'snap retailer access', 'snap-authorized retailer access', 'snap store access'], keys: ['food:without-vehicle-over-one-road-mile'], proxy: false },
    { words: ['broadband units', 'serviceable unit broadband', 'residential broadband units',
      'residential serviceable units', 'broadband serviceable units', 'residential broadband serviceable units'], keys: ['broadband:units-without-100-20'], proxy: false },
    { words: ['residential broadband serviceable locations', 'broadband serviceable locations'], keys: ['broadband:units-without-100-20'], proxy: true },
    { words: ['internet', 'broadband'], keys: ['broadband:without-100-20'], proxy: false },
    { words: ['cancer'], keys: ['cancer:001'], proxy: false },
    { words: ['violent crime'], keys: ['crime:violent-crime'], proxy: false },
    { words: ['property crime'], keys: ['crime:property-crime'], proxy: false },
    { words: ['crime', 'safety'], keys: ['crime:violent-crime', 'crime:property-crime'], proxy: false },
    { words: ['unemployment', 'jobs', 'employment'], keys: ['employment:unemployment-rate'], proxy: false },
    { words: ['air quality', 'air pollution', 'pollution', 'air'], keys: ['air:pm25-2020-2022'], proxy: false },
    { words: ['drinking water', 'water'], keys: ['water:health-violations-2023-2025'], proxy: false },
    { words: ['wildfire', 'fire'], keys: ['wildfire:risk-to-homes'], proxy: false },
    { words: ['heat', 'hot days'], keys: ['climate:hot-days-95f'], proxy: false },
    { words: ['commute'], keys: ['community:commute'], proxy: false },
    { words: ['primary care', 'doctors', 'health care', 'healthcare'], keys: ['healthcare:hpsa-primary-care'], proxy: false },
    { words: ['traffic', 'road safety'], keys: ['traffic:deaths-2019-2023'], proxy: false },
    { words: ['storms', 'severe weather'], keys: ['storms:storm-total'], proxy: false },
    { words: ['tornado', 'tornadoes'], keys: ['storms:storm-tornado'], proxy: false },
    { words: ['uninsured', 'health insurance'], keys: ['places:uninsured'], proxy: false },
  ];

  function normalize(text) {
    return text.toLowerCase().replace(/(\d),(?=\d)/g, "$1").replace(/[^a-z0-9]+/g, " ").trim();
  }

  // Index just the manifest. Searching never fetches county values.
  function create(families, labels) {
    const entries = [];
    for (const [family, collection] of Object.entries(families)) {
      for (const dataset of collection?.datasets || []) {
        const key = family + ":" + dataset.id;
        const title = family === "cancer" ? dataset.title.replace(/\s*\((female|male|both sexes)\)$/i, "") + " · " + dataset.sex : dataset.title;
        const aliases = SYNONYM_GROUPS.filter(g => g.keys.includes(key))
          .flatMap(g => g.words.map(word => ({ word: normalize(word), proxy: g.proxy })));
        const label = labels[family] || family;
        const name = normalize(title);
        const fields = normalize([title, label, key, dataset.hazardType, dataset.shortLabel, dataset.unit].join(" "));
        entries.push({ family, key, dataset, label, title, aliases, name, fields });
      }
    }
    function find(query) {
      const q = normalize(query);
      const terms = q.split(" ");
      const results = [];
      for (const item of entries) {
        const alias = item.aliases.find(a => a.word === q);
        const related = !alias && item.aliases.find(a => a.word.includes(q));
        const score = !q ? 5 : item.name === q || normalize(item.key) === q ? 0
          : alias ? 1 : item.name.startsWith(q) ? 2
          : item.name.includes(q) ? 3 : terms.every(t => item.fields.includes(t)) ? 4
          : related && q.length > 1 ? 5 : -1;
        if (score >= 0) results.push({ item, score, proxy: Boolean(alias?.proxy || (score === 5 && q && related?.proxy)) });
      }
      return results.sort((a, b) => a.score - b.score || a.item.title.localeCompare(b.item.title));
    }
    return { count: entries.length, find };
  }

  const api = { SYNONYM_GROUPS, create };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.AtlasMeasureSearch = api;
})(typeof window !== "undefined" ? window : globalThis);
