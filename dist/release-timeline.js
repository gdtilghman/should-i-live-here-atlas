/* EPA chemical releases and subsequent registry incidence are separate measures. */
(() => {
  'use strict';

  const ATLAS = './data/atlas-ct-2023/';
  const TIMELINE = './data/release-timeline/';
  const RELEASE_YEARS = [2014, 2017, 2018, 2020, 2024];
  const MODELED_RELEASE_YEAR = 2014;
  const POOLED_RELEASE_YEAR = 2017;
  const DEFAULT_CHEMICAL = 'Benzene';
  const number = new Intl.NumberFormat('en-US', { maximumFractionDigits: 7 });
  const rateNumber = new Intl.NumberFormat('en-US', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const color = d3.scaleThreshold().domain([350, 425, 500, 575]).range(
    [1, 2, 3, 4, 5].map(index => `var(--rate-${index})`)
  );
  const byId = id => document.getElementById(id);
  const ui = {
    release: byId('release-year'), chemical: byId('release-chemical'), state: byId('release-state'),
    facility: byId('release-facility'), releaseDetail: byId('release-readout'),
    window: byId('window-title'), years: byId('diagnosis-years'), coverage: byId('incidence-coverage'),
    cohort: byId('incidence-cohort'), example: byId('annual-example'),
    county: byId('incidence-county'), countyDetail: byId('county-incidence'),
  };
  const map = d3.select('#incidence-map');
  const shapes = map.select('#county-shapes');
  const markers = map.select('#release-locations');
  const selectedOutline = map.append('path').attr('class', 'county-outline');
  const params = new URLSearchParams(location.search);
  const projection = d3.geoAlbers();
  const path = d3.geoPath(projection);
  const files = new Map();
  const featuresByState = new Map();
  const states = new Map();
  let allFeatures = [], shownFeatures = [];
  let releaseData = null, annual = null, pooled = null, loadId = 0;
  let facilityId = params.get('facility') || '';
  let chemicalId = params.get('chemical') || DEFAULT_CHEMICAL;
  let chemicalLabel = '';
  let countyId = '';
  let diagnosis = params.get('diagnosis') || '';

  function load(url) {
    if (!files.has(url)) files.set(url, d3.json(url).catch(error => { files.delete(url); throw error; }));
    return files.get(url);
  }

  function setOptions(select, options, value) {
    select.replaceChildren(...options.map(([id, label]) => new Option(label, id)));
    if (options.some(([id]) => String(id) === String(value))) select.value = value;
  }

  function normalizeFeature(feature) {
    const geometry = feature.geometry;
    const normalize = coordinates => d3.geoArea({ type: 'Polygon', coordinates }) > Math.PI * 2
      ? coordinates.map(ring => [...ring].reverse()) : coordinates;
    geometry.coordinates = geometry.type === 'Polygon'
      ? normalize(geometry.coordinates) : geometry.coordinates.map(normalize);
    return feature;
  }

  async function getFeatures() {
    try {
      return GeometryDecode.decode(await load(ATLAS + 'counties.qd.json')).features;
    } catch (_) {
      return (await load(ATLAS + 'counties.geojson')).features;
    }
  }

  function followUpYears() {
    const first = Number(ui.release.value) + 1;
    return Array.from({ length: 5 }, (_, index) => first + index);
  }

  function coversWindow(record, years) {
    return years.every(year => Number.isFinite(record?.[year]?.[0]));
  }

  function rateFor(fips, years = followUpYears()) {
    if (diagnosis === 'pooled') {
      const row = pooled?.records?.[fips];
      return row?.status === 'available' && Number.isFinite(row.value) ? [row.value, row.low, row.high] : null;
    }
    const record = annual?.records?.[fips];
    return coversWindow(record, years) ? record[diagnosis] : null;
  }

  function countyLabel(feature) {
    return `${feature.properties.name}, ${feature.properties.stateName}`;
  }

  function renderCounty() {
    const county = shownFeatures.find(feature => feature.properties.fips === countyId);
    selectedOutline.attr('d', county ? path(county) : null);
    if (!county) {
      ui.countyDetail.textContent = 'Choose a county on the map or from the list.';
      return;
    }
    const row = rateFor(countyId);
    if (!row) {
      ui.countyDetail.textContent = `${countyLabel(county)} · No complete public incidence window for this view.`;
      return;
    }
    const intervalLabel = diagnosis === 'pooled' ? '95% confidence interval' : '95% credible interval';
    const format = diagnosis === 'pooled' ? rateNumber : number;
    const interval = Number.isFinite(row[1]) && Number.isFinite(row[2])
      ? ` (${intervalLabel} ${format.format(row[1])}–${format.format(row[2])})` : '';
    const population = diagnosis === 'pooled' ? 'people' : 'women';
    ui.countyDetail.textContent = `${countyLabel(county)} · ${format.format(row[0])} per 100,000 ${population}${interval}`;
  }

  function chooseCounty(id) {
    countyId = id;
    ui.county.value = id;
    renderCounty();
  }

  function setArea() {
    shownFeatures = featuresByState.get(ui.state.value) || allFeatures;
    projection.fitExtent([[20, 17], [820, 473]], { type: 'FeatureCollection', features: shownFeatures });
    shapes.selectAll('path').data(shownFeatures, feature => feature.properties.fips).join('path')
      .attr('class', 'county').attr('data-fips', feature => feature.properties.fips).attr('d', path)
      .on('click', (_event, feature) => chooseCounty(feature.properties.fips))
      .selectAll('title').data(feature => [feature]).join('title');
    const choices = shownFeatures.map(feature => [feature.properties.fips, countyLabel(feature)])
      .sort((left, right) => left[1].localeCompare(right[1]));
    setOptions(ui.county, [['', 'Select a county'], ...choices], countyId);
    countyId = ui.county.value;
    ui.county.disabled = false;
  }

  function renderIncidence() {
    const years = followUpYears();
    let covered = 0;
    shapes.selectAll('path').attr('fill', feature => {
      const row = rateFor(feature.properties.fips, years);
      if (!row) return 'var(--no-data)';
      covered++;
      return color(row[0]);
    }).select('title').text(feature => {
      const row = rateFor(feature.properties.fips, years);
      const format = diagnosis === 'pooled' ? rateNumber : number;
      return `${countyLabel(feature)} · ${row ? format.format(row[0]) + ' per 100,000' : 'Unavailable'}`;
    });
    const pooledView = diagnosis === 'pooled';
    const label = pooledView ? `${years[0]}–${years[4]} pooled` : `${diagnosis} annual`;
    const scope = pooledView ? 'NCI/CDC State Cancer Profiles' : annual?.label;
    ui.cohort.textContent = pooledView
      ? 'All cancer sites, both sexes · Age-adjusted cases per 100,000 people per year'
      : 'All cancers in women · Modeled age-adjusted cases per 100,000 women per year';
    const alternate = Number(ui.release.value) === POOLED_RELEASE_YEAR && diagnosis !== 'pooled'
      ? ' The pooled view has wider coverage.' : '';
    ui.coverage.textContent = !(pooledView ? pooled : annual)
      ? `${label} · Cancer rates could not load. Reload to try again.`
      : covered
      ? `${label} · ${number.format(covered)} of ${number.format(shownFeatures.length)} areas have coverage · ${scope}`
      : `${label} · No complete ${years[0]}–${years[4]} county window in this view.${alternate}`;
    ui.example.hidden = !annual || pooledView || covered > 0;
    renderCounty();
  }

  function updateLink() {
    const next = new URLSearchParams({ release: ui.release.value, diagnosis });
    if (ui.state.value) next.set('state', ui.state.value);
    if (chemicalId) next.set('chemical', chemicalId);
    if (facilityId) next.set('facility', facilityId);
    history.replaceState(null, '', `?${next}`);
  }

  function renderYears() {
    const years = followUpYears();
    const choices = years.map(year => [String(year), String(year)]);
    if (Number(ui.release.value) === POOLED_RELEASE_YEAR) choices.push(['pooled', `${years[0]}–${years[4]} pooled`]);
    if (!choices.some(([id]) => id === diagnosis)) {
      diagnosis = Number(ui.release.value) === POOLED_RELEASE_YEAR ? 'pooled' : String(years[0]);
    }
    ui.window.textContent = `Five years after the ${ui.release.value} release`;
    ui.years.replaceChildren(...choices.map(([id, label]) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.dataset.diagnosis = id;
      button.textContent = label;
      button.setAttribute('aria-pressed', String(diagnosis === id));
      button.addEventListener('click', () => {
        diagnosis = id;
        for (const sibling of ui.years.children) {
          sibling.setAttribute('aria-pressed', String(sibling === button));
        }
        renderIncidence();
        updateLink();
      });
      return button;
    }));
  }

  function chemicalGroup() {
    return releaseData?.chemicals?.[chemicalId];
  }

  function renderRelease(highlightCounty = false) {
    const group = chemicalGroup();
    const entries = group ? Object.keys(group.releases).filter(id =>
      !ui.state.value || releaseData.facilities[id][1] === ui.state.value
    ) : [];
    const locations = entries.map(id => {
      const [name, state] = releaseData.facilities[id];
      return [id, ui.state.value ? name : `${name}, ${states.get(state)}`];
    });
    const names = d3.rollup(locations, group => group.length, ([, name]) => name);
    const choices = locations.map(([id, name]) => [id, names.get(name) > 1 ? `${name} (${id})` : name])
      .sort((left, right) => left[1].localeCompare(right[1]));
    const inView = entries.includes(facilityId);
    setOptions(ui.facility, [['', 'Choose a reporting facility'], ...choices], inView ? facilityId : '');
    ui.facility.disabled = !entries.length;
    const site = inView ? releaseData.facilities[facilityId] : null;
    if (site) {
      const amounts = group.releases[facilityId].map(amount => `${number.format(amount)} ${group.unit}`);
      ui.releaseDetail.textContent = `${group.name} · ${amounts.join(' and ')} reported on site at ${site[0]} in ${ui.release.value}.`;
      if (highlightCounty) {
        const candidates = shownFeatures.filter(feature => feature.properties.state === site[1] &&
          d3.geoContains(feature, [site[2], site[3]]));
        if (candidates.length === 1) chooseCounty(candidates[0].properties.fips);
      }
    } else if (group) {
      ui.releaseDetail.textContent = facilityId
        ? 'The previous facility has no mapped positive report in this selection. Choose another reporting facility.'
        : `${number.format(entries.length)} facilities report a positive on-site amount for this selection.`;
    } else if (releaseData) {
      ui.releaseDetail.textContent = `${chemicalLabel} has no mapped positive reports for ${ui.release.value}.`;
    }
    markers.selectAll('circle').data(entries, id => id).join('circle')
      .attr('class', 'map-facility').classed('is-selected', id => id === facilityId)
      .attr('r', id => id === facilityId ? 6 : ui.state.value ? 2.5 : 1.6)
      .attr('transform', id => {
        const [, , longitude, latitude] = releaseData.facilities[id];
        return `translate(${projection([longitude, latitude])})`;
      })
      .on('click', (_event, id) => {
        facilityId = id;
        renderRelease(true);
        updateLink();
      }).filter(id => id === facilityId).raise();
  }

  async function selectRelease() {
    const current = ++loadId;
    const year = Number(ui.release.value);
    releaseData = null;
    ui.chemical.disabled = true;
    ui.releaseDetail.textContent = 'Loading EPA reports…';
    renderYears();
    renderRelease();
    renderIncidence();
    try {
      const data = await load(`${TIMELINE}tri-${year}.json`);
      if (current !== loadId) return;
      if (data.year !== year || data.schemaVersion !== 1) throw new Error('TRI data mismatch');
      releaseData = data;
      const groups = Object.entries(data.chemicals);
      const match = groups.find(([, group]) => group.name === chemicalId || group.aliases.includes(chemicalId));
      const benzene = groups.find(([, group]) => group.name === DEFAULT_CHEMICAL);
      if (!Object.hasOwn(data.chemicals, chemicalId) && !chemicalLabel) chemicalId = match?.[0] ?? benzene?.[0] ?? groups[0][0];
      const selected = chemicalGroup();
      if (selected) chemicalLabel = selected.name;
      const options = groups.map(([id, group]) => [id, group.name]).sort((a, b) => a[1].localeCompare(b[1]));
      if (!selected) options.unshift([chemicalId, `${chemicalLabel} — no reports this year`]);
      setOptions(ui.chemical, options, chemicalId);
      ui.chemical.disabled = false;
      renderRelease(true);
      updateLink();
    } catch (_) {
      if (current === loadId) ui.releaseDetail.textContent = 'EPA reports could not load for this year. Choose another year or reload.';
    }
  }

  async function init() {
    ui.release.onchange = () => { diagnosis = ''; selectRelease(); };
    ui.chemical.onchange = () => {
      chemicalId = ui.chemical.value;
      chemicalLabel = chemicalGroup()?.name || chemicalLabel;
      renderRelease(true);
      updateLink();
    };
    ui.state.onchange = () => { setArea(); renderIncidence(); renderRelease(true); updateLink(); };
    ui.facility.onchange = () => { facilityId = ui.facility.value; renderRelease(true); updateLink(); };
    ui.county.onchange = () => chooseCounty(ui.county.value);
    ui.example.onclick = () => {
      ui.release.value = MODELED_RELEASE_YEAR;
      if (!shownFeatures.some(feature => coversWindow(annual.records[feature.properties.fips], annual.years))) {
        ui.state.value = '';
        setArea();
      }
      diagnosis = '';
      selectRelease();
      ui.years.querySelector('button').focus();
    };
    const [features, annualData, pooledData] = await Promise.allSettled([
      getFeatures(), load(TIMELINE + 'annual-incidence.json'), load(ATLAS + 'layers/cancer-001.json'),
    ]);
    if (features.status !== 'fulfilled') {
      ui.coverage.textContent = 'County map could not load. Reload to try again.';
      return;
    }
    if (annualData.status === 'fulfilled') annual = annualData.value;
    if (pooledData.status === 'fulfilled') pooled = pooledData.value;
    allFeatures = features.value.map(normalizeFeature);
    for (const feature of allFeatures) {
      const { state, stateName } = feature.properties;
      states.set(state, stateName);
      if (!featuresByState.has(state)) featuresByState.set(state, []);
      featuresByState.get(state).push(feature);
    }
    const areas = [...states].sort((a, b) => a[1].localeCompare(b[1]));
    setOptions(ui.state, [['', 'All lower 48 states'], ...areas], params.get('state') ?? '');
    ui.state.disabled = false;
    setOptions(ui.release, RELEASE_YEARS.map(year => [year, year]), params.get('release') ?? RELEASE_YEARS[0]);
    ui.release.disabled = false;
    setArea();
    await selectRelease();
  }

  init().catch(() => { ui.coverage.textContent = 'Comparison could not load. Reload to try again.'; });
})();
