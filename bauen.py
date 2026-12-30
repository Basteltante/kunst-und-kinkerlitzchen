"""Baut die Website aus inhalt/ und bilder/ nach _site/."""
import json
import os
import shutil
from html import escape
from pathlib import Path
from urllib.parse import quote

from PIL import Image, ImageOps

try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
except ImportError:
    pass  # nur für HEIC-Fotos nötig

WURZEL = Path(__file__).parent
ZIEL = WURZEL / "_site"
BREITEN = (480, 960, 1600)
BEREICHE = ["Drahtpapier", "Geschenkumschläge", "Wichtel", "Fensterdeko", "Kerzen", "Filz", "Handgefertigter Schmuck", "Design aus Beton", "Und mehr"]
# Bereiche mit eigener Seite: Bereich -> (Datei, Name im Menü)
SEITEN = {"Handgefertigter Schmuck": ("schmuck.html", "Schmuck"), "Design aus Beton": ("beton.html", "Beton")}
URL = os.environ.get("SEITEN_URL", "").rstrip("/")


def e(text):
    return escape(str(text or ""), quote=True)


def verschleiert(text):
    """Als HTML-Entities, damit einfache Adress-Sammler die E-Mail nicht finden."""
    return "".join(f"&#{ord(z)};" for z in text)


def foto_bauen(pfad):
    """Legt verkleinerte Fassungen ohne Metadaten (auch ohne Standort) an."""
    quelle = WURZEL / "bilder" / str(pfad).removeprefix("/").removeprefix("bilder/")
    try:
        with Image.open(quelle) as roh:
            icc = roh.info.get("icc_profile")
            bild = ImageOps.exif_transpose(roh).convert("RGB")
    except Exception as fehler:
        print(f"::warning::Foto übersprungen: {pfad} ({fehler})")
        return None
    breiten = [b for b in BREITEN if b < bild.width] or []
    if len(breiten) < len(BREITEN):
        breiten.append(bild.width)
    stamm = quelle.stem
    namen = []
    for b in breiten:
        h = round(bild.height * b / bild.width)
        name = f"{stamm}-{b}.webp"
        extra = {"icc_profile": icc} if icc else {}
        bild.resize((b, h), Image.LANCZOS).save(ZIEL / "fotos" / name, quality=82, method=4, **extra)
        namen.append((f"fotos/{quote(name)}", b))
    teilen = f"fotos/{stamm}-teilen.jpg"
    klein = bild.copy()
    klein.thumbnail((1200, 1200))
    klein.save(ZIEL / teilen, quality=82)
    return {
        "srcset": ", ".join(f"{n} {b}w" for n, b in namen),
        "klein": namen[0][0],
        "gross": namen[-1][0],
        "teilen": quote(teilen),
        "w": bild.width,
        "h": bild.height,
    }


def werke_lesen():
    werke = []
    for datei in sorted((WURZEL / "inhalt" / "werke").glob("*.json"), reverse=True):
        try:
            w = json.loads(datei.read_text("utf-8"))
        except ValueError as fehler:
            print(f"::warning::Werk übersprungen: {datei.name} ({fehler})")
            continue
        if w.get("sichtbar") is False:
            continue
        fotos = w.get("fotos") or []
        if isinstance(fotos, str):
            fotos = [fotos]
        w["fotos"] = [f for f in map(foto_bauen, fotos) if f]
        if not w["fotos"]:
            print(f"::warning::Werk ohne Foto übersprungen: {datei.name}")
            continue
        if w.get("bereich") not in BEREICHE:
            w["bereich"] = "Und mehr"
        werke.append(w)
    # „Ganz vorne“ zuerst, sonst das Neueste zuerst
    return sorted(werke, key=lambda w: not w.get("vorne"))


def angaben(w):
    return " · ".join(e(w[k]) for k in ("groesse", "material") if w.get(k))


def karte(w, nr):
    f = w["fotos"][0]
    r = f["w"] / f["h"]
    mehr = f'<span class="anzahl">{len(w["fotos"])} Fotos</span>' if len(w["fotos"]) > 1 else ""
    zeile = angaben(w)
    return f"""<li class="werk" style="--r:{r:.4f}" data-nr="{nr}" data-bereich="{e(w['bereich'])}"{' data-xmas' if w.get('weihnachtlich') else ''}>
<a href="{f['gross']}" aria-label="{e(w['titel'])} groß ansehen"><img src="{f['klein']}" srcset="{f['srcset']}" sizes="(max-width:640px) 60vw, 420px" width="{f['w']}" height="{f['h']}" alt="{e(w['titel'])}" loading="lazy" decoding="async">{mehr}</a>
<h3>{e(w['titel'])}</h3>{f'<p>{zeile}</p>' if zeile else ''}
</li>"""


def leine(werke, klasse):
    stuecke = []
    for nr, w in werke:
        f = w["fotos"][0]
        stuecke.append(
            f'<li><a href="{f["gross"]}" data-nr="{nr}" aria-label="{e(w["titel"])} groß ansehen">'
            f'<img src="{f["klein"]}" srcset="{f["srcset"]}" sizes="(max-width:640px) 32vw, 230px" '
            f'width="{f["w"]}" height="{f["h"]}" alt="{e(w["titel"])}" loading="lazy"></a></li>'
        )
    return f"""<div class="leine {klasse}">
<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path class="s1" d="M0 0Q50 200 100 0"/><path class="s2" d="M0 0Q50 200 100 0"/></svg>
<ul>{''.join(stuecke)}</ul></div>"""


def seite(titel, inhalt, s, kopf="", skript="", datei="", kontakt="./#kontakt"):
    vorlage = (WURZEL / "vorlage" / "seite.html").read_text("utf-8")
    for k, v in {
        "TITEL": e(titel), "NAME": e(s["name"]), "KOPF": kopf, "INHALT": inhalt, "SKRIPT": skript,
        "KONTAKT": kontakt,
        "UNTERSEITEN": "".join(f'<a href="{d}"{" aria-current=page" if d == datei else ""}>{e(n)}</a>' for d, n in SEITEN.values()),
        "SAISON": json.dumps([s.get("saison") or "automatisch", s.get("saison_von") or "11-15", s.get("saison_bis") or "01-06"]).replace("<", "\\u003c"),
        "IMPRESSUM": '<a href="impressum.html">Impressum</a>' if (s.get("impressum") or "").strip() else "",
    }.items():
        vorlage = vorlage.replace("{{" + k + "}}", v)
    return vorlage


def absaetze(text):
    return "".join(f"<p>{e(a).replace(chr(10), '<br>')}</p>" for a in text.strip().split("\n\n"))


def datenschutz(s, mail):
    formular = """<h2>Kontaktformular</h2>
<p>Wenn du das Formular abschickst, gehen dein Name, deine E-Mail-Adresse und deine Nachricht über den Dienst Web3Forms (Web3Creative, Indien) an mein Postfach. Der Dienst speichert die Nachricht und kann dabei auch deine IP-Adresse, Angaben zum Browser und den Zeitpunkt erfassen. Die Daten können außerhalb der EU verarbeitet werden. Mehr dazu in der <a href="https://web3forms.com/privacy">Datenschutzerklärung von Web3Forms</a>. Wenn du das nicht möchtest, schreib einfach direkt eine E-Mail.</p>
""" if s.get("formular_schluessel") else """<h2>Kontaktformular</h2>
<p>Das Formular öffnet dein eigenes E-Mail-Programm. Die Website selbst überträgt und speichert deine Eingaben nicht.</p>
"""
    return f"""<article class="text"><h1>Datenschutz</h1>
<p>Diese Seite setzt keine Cookies, zählt keine Besucher und lädt keine Schriften oder Bilder von fremden Anbietern.</p>
<h2>Hosting</h2>
<p>Die Seite liegt bei GitHub Pages (GitHub Inc., USA). Beim Aufruf verarbeitet GitHub deine IP-Adresse, um die Seite auszuliefern und den Dienst zu schützen. Mehr dazu in der <a href="https://docs.github.com/site-policy/privacy-policies/github-general-privacy-statement">Datenschutzerklärung von GitHub</a>.</p>
{formular}<h2>E-Mail</h2>
<p>Wenn du mir schreibst, nutze ich deine Angaben nur, um dir zu antworten.</p>
<h2>Deine Rechte</h2>
<p>Du kannst jederzeit erfahren, welche Daten ich von dir habe, und sie berichtigen oder löschen lassen. Schreib dazu an <a href="mailto:{mail}">{mail}</a>. Du kannst dich außerdem bei einer Datenschutz-Aufsichtsbehörde beschweren.</p></article>"""


def daten_skript(werke):
    daten = [{"t": w["titel"], "a": angaben(w), "f": [[f["gross"], f["srcset"], f["w"], f["h"]] for f in w["fotos"]]} for w in werke]
    return f'<script id="daten" type="application/json">{json.dumps(daten, ensure_ascii=False).replace("<", chr(92) + "u003c")}</script>\n<script src="seite.js" defer></script>'


def kopfdaten(s, titel, text, datei="", foto=None):
    kopf = f'<meta name="description" content="{e(text)}">\n<meta property="og:title" content="{e(titel)}">\n<meta property="og:description" content="{e(text)}">'
    if URL:
        kopf += f'\n<meta property="og:url" content="{e(URL)}/{datei}">'
        if foto:
            kopf += f'\n<meta property="og:image" content="{e(URL)}/{foto["teilen"]}">'
    return kopf


def kontakt_und_ansicht(s, mail, werke, satz):
    schluessel = (s.get("formular_schluessel") or "").strip()
    return f"""<section id="kontakt" aria-labelledby="k">
<div><h2 id="k">Schreib mir</h2>
<p>{satz}</p>
<p><a class="mail" href="mailto:{mail}">{mail}</a></p></div>
<form action="mailto:{mail}" method="post" enctype="text/plain" data-schluessel="{e(schluessel)}">
<label>Dein Name<input name="name" autocomplete="name" required></label>
<label>Deine E-Mail-Adresse<input name="email" type="email" autocomplete="email" required></label>
<label>Um welches Stück geht es? <small>(freiwillig)</small><input name="stueck" list="stuecke"></label>
<datalist id="stuecke">{''.join(f'<option value="{e(w["titel"])}">' for w in werke)}</datalist>
<label>Deine Nachricht<textarea name="nachricht" rows="5" required></textarea></label>
<input type="checkbox" name="botcheck" tabindex="-1" autocomplete="off" hidden>
<button type="submit">Nachricht senden</button>
<p class="hinweis">{'Mit dem Senden geht deine Nachricht über den Dienst Web3Forms an mich.' if schluessel else 'Beim Senden öffnet sich dein E-Mail-Programm mit der fertigen Nachricht.'} <a href="datenschutz.html">Datenschutz</a></p>
<p class="meldung" role="status"></p>
</form>
</section>
<dialog id="gross" aria-label="Großansicht">
<button type="button" class="zu" aria-label="Schließen">×</button>
<button type="button" class="vor" aria-label="Vorheriges Bild">‹</button>
<img alt=""><button type="button" class="weiter" aria-label="Nächstes Bild">›</button>
<div class="legende"><div><h3></h3><p></p></div><button type="button" class="fragen">Zu diesem Stück schreiben</button></div>
</dialog>"""


def bereichsseite(s, mail, bereich, werke):
    """Eigene Seite für einen Bereich, auch solange es noch keine Fotos gibt."""
    datei, _ = SEITEN[bereich]
    text = next((t["text"] for t in s.get("bereich_texte") or [] if t.get("bereich") == bereich and t.get("text")), "")
    if werke:
        liste = '<ul class="werke">\n' + "".join(karte(w, n) for n, w in enumerate(werke)) + "\n</ul>"
    else:
        liste = '<p class="bald">Hier zeige ich bald die ersten Stücke. Wenn du jetzt schon neugierig bist, <a href="#kontakt">schreib mir</a>.</p>'
    inhalt = f"""<section class="bereich">
<h1>{e(bereich)}</h1>
{f'<p class="bereichstext">{e(text)}</p>' if text else ''}
{liste}
</section>
{kontakt_und_ansicht(s, mail, werke, "Dir gefällt ein Stück, oder du hast eine Frage? Ich freue mich über deine Nachricht.")}"""
    kopf = kopfdaten(s, bereich, text or f"{bereich} von {s['name']}. {s.get('leitsatz') or ''}", datei, werke[0]["fotos"][0] if werke else None)
    (ZIEL / datei).write_text(seite(f"{bereich} – {s['name']}", inhalt, s, kopf, daten_skript(werke), datei, "#kontakt"), "utf-8")


def main():
    shutil.rmtree(ZIEL, ignore_errors=True)
    (ZIEL / "fotos").mkdir(parents=True)
    s = json.loads((WURZEL / "inhalt" / "einstellungen.json").read_text("utf-8"))
    mail = verschleiert(s["email"])
    werke = werke_lesen()
    nummeriert = list(enumerate(werke))
    xmas = [(n, w) for n, w in nummeriert if w.get("weihnachtlich")][:5]
    sonst = [(n, w) for n, w in nummeriert if not w.get("weihnachtlich")][:5]

    vorhanden = [b for b in BEREICHE if any(w["bereich"] == b for w in werke)]
    knopf = '<button type="button" data-filter="{0}" aria-pressed="{2}">{1}</button>'
    filter_ = knopf.format("", "Alle", "true") + "".join(knopf.format(e(b), e(b), "false") for b in vorhanden)
    if any(w.get("weihnachtlich") for w in werke):
        filter_ += '<button type="button" data-filter="*xmas" aria-pressed="false" class="nur-sonst">Weihnachten</button>'

    texte = "".join(f'<p class="bereichstext" data-text="{e(t.get("bereich"))}" hidden>{e(t["text"])}</p>' for t in s.get("bereich_texte") or [] if t.get("text"))

    name_html = e(s["name"]).replace(" &amp; ", ' <span class="und">&amp;</span> ')
    auftrag = f'<p class="auftrag">{e(s["auftrag"])} <a href="#kontakt">Wunsch schicken</a></p>' if (s.get("auftrag") or "").strip() else ""
    inhalt = f"""<section class="auftakt">
<h1>{name_html}</h1>
<p>{e(s.get('leitsatz'))}</p>
{auftrag}
{leine(xmas or sonst, 'nur-xmas')}
{leine(sonst or xmas, 'nur-sonst')}
</section>
<section id="galerie" aria-labelledby="g">
<h2 id="g">Galerie</h2>
<div class="filter" role="group" aria-label="Bereich auswählen">{filter_}</div>
{texte}
<ul class="werke">
{''.join(karte(w, n) for n, w in nummeriert)}
</ul>
</section>
{kontakt_und_ansicht(s, mail, werke, "Dir gefällt ein Stück, oder du wünschst dir ein eigenes Motiv aus Drahtpapier? Ich freue mich über deine Nachricht.")}"""
    kopf = kopfdaten(s, s["name"], f"{s.get('leitsatz') or ''} Kunsthandwerk aus Drahtpapier, Geschenkumschläge, Wichtel und mehr.", foto=(sonst or xmas)[0][1]["fotos"][0] if werke else None)

    (ZIEL / "index.html").write_text(seite(s["name"], inhalt, s, kopf, daten_skript(werke)), "utf-8")
    for bereich in SEITEN:
        bereichsseite(s, mail, bereich, [w for w in werke if w["bereich"] == bereich])
    (ZIEL / "datenschutz.html").write_text(seite("Datenschutz", datenschutz(s, mail), s), "utf-8")
    if (s.get("impressum") or "").strip():
        (ZIEL / "impressum.html").write_text(seite("Impressum", f'<article class="text"><h1>Impressum</h1>{absaetze(s["impressum"])}<p>E-Mail: <a href="mailto:{mail}">{mail}</a></p></article>', s), "utf-8")
    for datei in ("seite.css", "seite.js", "symbol.svg"):
        shutil.copy(WURZEL / "vorlage" / datei, ZIEL / datei)
    shutil.copytree(WURZEL / "vorlage" / "schriften", ZIEL / "schriften")
    print(f"{len(werke)} Werke gebaut")


if __name__ == "__main__":
    main()
