(() => {
  const $ = (s, w = document) => w.querySelector(s);
  const $$ = (s, w = document) => [...w.querySelectorAll(s)];
  const saison = document.documentElement.classList.contains('xmas');
  const daten = JSON.parse($('#daten').textContent);

  // Galerie: zur Saison Weihnachtliches zuerst, sonst zuletzt
  const liste = $('.werke');
  const karten = $$('.werk');
  const rang = k => ('xmas' in k.dataset) === saison ? 0 : 1;
  karten.sort((a, b) => rang(a) - rang(b)).forEach(k => liste.append(k));

  function filtern(wert) {
    for (const k of karten) {
      const xmas = 'xmas' in k.dataset;
      k.hidden = wert === '' ? xmas && !saison : wert === '*xmas' ? !xmas : k.dataset.bereich !== wert;
    }
    $$('.bereichstext').forEach(t => { t.hidden = t.dataset.text !== wert; });
    // Gibt es gerade nur Weihnachtliches, bleibt es sichtbar
    if (karten.every(k => k.hidden)) karten.forEach(k => { k.hidden = false; });
  }
  $$('[data-filter]').forEach(b => b.addEventListener('click', () => {
    $$('[data-filter]').forEach(x => x.setAttribute('aria-pressed', x === b));
    filtern(b.dataset.filter);
  }));
  // Bereichsseiten haben keine Filterknöpfe und zeigen immer alles
  if ($('[data-filter]')) filtern('');

  // Großansicht
  const dialog = $('#gross');
  const bild = $('img', dialog);
  let folge = [], stelle = 0;
  function zeigen(i) {
    stelle = (i + folge.length) % folge.length;
    const [nr, f] = folge[stelle];
    const w = daten[nr];
    const [src, srcset, breite, hoehe] = w.f[f];
    bild.removeAttribute('srcset');
    bild.width = breite; bild.height = hoehe;
    bild.sizes = '100vw'; bild.srcset = srcset; bild.src = src; bild.alt = w.t;
    $('h3', dialog).textContent = w.t;
    $('.legende p', dialog).innerHTML = w.a; // bereits beim Bauen maskiert
  }
  function oeffnen(nr) {
    let nummern = karten.filter(k => !k.hidden).map(k => +k.dataset.nr);
    if (!nummern.includes(nr)) nummern = [nr, ...nummern];
    folge = nummern.flatMap(n => daten[n].f.map((_, f) => [n, f]));
    zeigen(folge.findIndex(x => x[0] === nr));
    dialog.showModal();
  }
  document.addEventListener('click', ev => {
    const a = ev.target.closest('.werk a, .leine a');
    if (!a || ev.ctrlKey || ev.metaKey || ev.shiftKey) return;
    ev.preventDefault();
    oeffnen(+(a.dataset.nr ?? a.closest('.werk').dataset.nr));
  });
  $('.zu').onclick = () => dialog.close();
  $('.vor').onclick = () => zeigen(stelle - 1);
  $('.weiter').onclick = () => zeigen(stelle + 1);
  dialog.addEventListener('keydown', ev => {
    if (ev.key === 'ArrowLeft') zeigen(stelle - 1);
    if (ev.key === 'ArrowRight') zeigen(stelle + 1);
  });
  let start = null;
  bild.addEventListener('touchstart', ev => { start = ev.touches.length === 1 ? ev.touches[0].clientX : null; }, { passive: true });
  bild.addEventListener('touchend', ev => {
    if (start === null) return;
    const weg = ev.changedTouches[0].clientX - start;
    if (Math.abs(weg) > 45) zeigen(stelle + (weg < 0 ? 1 : -1));
    start = null;
  });

  // Kontakt
  const form = $('form');
  const meldung = $('.meldung');
  $('.fragen').onclick = () => {
    form.elements.stueck.value = daten[folge[stelle][0]].t;
    dialog.close();
    $('#kontakt').scrollIntoView();
    form.elements.name.focus({ preventScroll: true });
  };
  form.addEventListener('submit', async ev => {
    ev.preventDefault();
    const f = Object.fromEntries(new FormData(form));
    const betreff = f.stueck ? `Anfrage zu: ${f.stueck}` : 'Nachricht über die Website';
    const key = form.dataset.schluessel;
    const adresse = $('.mail').textContent;
    if (!key) {
      location.href = `mailto:${adresse}?subject=${encodeURIComponent(betreff)}&body=${encodeURIComponent(`${f.nachricht}\n\n${f.name}\n${f.email}`)}`;
      return;
    }
    const knopf = $('[type=submit]', form);
    knopf.disabled = true;
    meldung.textContent = '';
    try {
      const r = await fetch('https://api.web3forms.com/submit', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
        body: JSON.stringify({ access_key: key, subject: betreff, name: f.name, email: f.email, Stück: f.stueck, Nachricht: f.nachricht, botcheck: form.elements.botcheck.checked }),
      });
      if (!(await r.json()).success) throw new Error();
      form.reset();
      meldung.textContent = 'Danke, deine Nachricht ist angekommen. Ich melde mich bei dir.';
    } catch {
      meldung.textContent = `Das hat leider nicht geklappt. Schreib mir bitte direkt an ${adresse}.`;
    }
    knopf.disabled = false;
  });
})();
