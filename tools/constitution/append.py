"""Write constitucion/notes.json: the Gaceta Oficial publication and Enmienda notes of the Constitution.

    python tools/constitution/append.py [PDF_5908] [PDF_5453] [OCR_6323_TXT]

Reads (or downloads) the official G.O. N° 5.908 Extraordinario of 19 February 2009 as hosted by the INE
(https://ine.gob.ve/wp-content/uploads/2024/08/1-ConstitucionVzla_GacetaOficial_5908.pdf) and the copy of
G.O. N° 5.453 Extraordinario of 24 March 2000 published by ConstitutionNet, extracts text with
`pdftotext -layout`, and records: the 5.908 masthead and summary, the five official footnotes
"(Ver Enmienda Nº 1 de fecha 15 de febrero de 2009)" with the article each follows, Article 2 and the sanction
clause of Enmienda N° 1, and the publication line of the 5.453 reprint. Each quoted note is checked against the
extracted text (whitespace-normalised) and N/N match is printed. Commit with Kind: documentation.

It also records Arts. CUARTO and QUINTO of the Decreto Constituyente of 8 August 2017 (Normas para garantizar
el pleno funcionamiento institucional de la Asamblea Nacional Constituyente en armonía con los Poderes Públicos
constituidos), G.O. N° 6.323 Extraordinario pp. 26-27, by which the 2017-2020 Asamblea Nacional Constituyente
placed its acts above the Constitution. Those pages are images only: the quotes are a transcription of the
official scan (U6323), checked against a Tesseract (spa, 300 dpi) reading of pp. 26-27 when a third argument
gives that reading as a text file.
"""
import json, re, subprocess, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
U5908 = 'https://ine.gob.ve/wp-content/uploads/2024/08/1-ConstitucionVzla_GacetaOficial_5908.pdf'
U5453 = ('https://constitutionnet.org/sites/default/files/'
         'constituciion_publicada_en_gaceta_oficial_extraordinaria_n_5454_del_24_marzo_2000.pdf')
U6323 = 'http://www.gacetaoficial.gob.ve/storage/2017/T028700015961-0-6.323_08-08-2017-000.pdf'
ANC = [
    ('Decreto Constituyente de 8 de agosto de 2017 (G.O. N° 6.323 Extraordinario), Art. CUARTO',
     'CUARTO. Los actos normativos y decisiones que sobre esta materia dicte la Asamblea Nacional Constituyente, '
     'se regirán por los principios de legalidad, responsabilidad, eficiencia, eficacia, transparencia, publicidad '
     'y participación ciudadana, y a la vez, la Constitución de 1999 y el resto del ordenamiento jurídico vigente, '
     'mantendrán su vigencia en todo aquello que no colide o sea contradictorio con dichos actos, ninguno de los '
     'cuales pondrán ir en contra de la progresividad de los derechos, ni de los logros alcanzados por el pueblo '
     'venezolano en materia social.'),
    ('Decreto Constituyente de 8 de agosto de 2017 (G.O. N° 6.323 Extraordinario), Art. QUINTO',
     'QUINTO. Todos los organismos del Poder Público quedan subordinados a la Asamblea Nacional Constituyente, y '
     'están obligados a cumplir y hacer cumplir los actos jurídicos que emanen dicha Asamblea dirigidos a los fines '
     'de preservación de la paz y tranquilidad pública, soberanía e independencia nacional, estabilidad del sistema '
     'socioeconómico y financiero, y garantía efectiva de los derechos de todo el pueblo venezolano.'),
]


def norm(s):
    return re.sub(r'\s+', ' ', s).strip()


def pdftext(arg, url):
    p = Path(arg) if arg else None
    if not p:
        p = ROOT / Path(url).name
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        p.write_bytes(urllib.request.urlopen(req, timeout=120).read())
    b = subprocess.run(['pdftotext', '-layout', str(p), '-'], capture_output=True, check=True).stdout
    try:
        return b.decode('utf-8')
    except UnicodeDecodeError:
        return b.decode('latin-1')


def main():
    a = sys.argv[1:] + [None, None, None]
    t = pdftext(a[0], U5908)
    t2 = pdftext(a[1], U5453)
    notes = []
    head = norm(re.search(r'Caracas, jueves 19 de febrero de 2009 N.\s?5\.908 Extraordinario', t).group(0))
    summ = norm(re.search(r'Constituci.n de la Rep.blica Bolivariana de Venezuela, con la Enmienda\s+N. 1 aprobada'
                          r'[\s\S]+?Bolivariana\.', t).group(0))
    notes.append({'provision': 'Gaceta Oficial N° 5.908 Extraordinario (19 February 2009)', 'note': head + '. ' + summ,
                  'source': U5908})
    for m in re.finditer(r'\(Ver Enmienda N. 1 de fecha 15 de febrero de 2009\)', t):
        art = re.findall(r'Art.culo (\d+)\.', t[:m.start()])[-1]
        notes.append({'provision': f'Art. {art}', 'note': m.group(0), 'source': U5908})
    e = t.rfind('ENMIENDA N')
    art2 = norm(re.search(r'Art.culo 2\. Impr.mase[\s\S]+?Federaci.n\.', t[e:]).group(0))
    notes.append({'provision': 'Enmienda N° 1 (15 February 2009), Art. 2 and sanction', 'note': art2, 'source': U5908})
    pub = norm(t2.splitlines()[0] + ' ' + t2.splitlines()[1])
    notes.append({'provision': 'Gaceta Oficial N° 5.453 Extraordinario (24 March 2000), reprint',
                  'note': pub, 'source': U5453})
    ok = sum(norm(n['note'].split('. Constituci')[0]) in norm(t + ' ' + t2) for n in notes)
    ocr = norm(Path(a[2]).read_text(encoding='utf-8')) if a[2] else None
    for prov, q in ANC:
        notes.append({'provision': prov, 'note': q, 'source': U6323})
        ok += bool(ocr and norm(q) in ocr)
    out = {'status': [], 'notes': notes}
    (ROOT / 'constitucion/notes.json').write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n',
                                                 encoding='utf-8', newline='\n')
    print(f'{len(notes)} notes; {ok}/{len(notes)} match')


if __name__ == '__main__':
    main()
