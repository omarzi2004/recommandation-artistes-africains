"""Convertit le HTML de la note en document Word natif : titres, listes, tableaux et legendes modifiables."""
import pathlib, urllib.parse, urllib.request
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from lxml import html

VERT, GRIS, LARGEUR = RGBColor(0x00, 0x59, 0x4F), RGBColor(0x55, 0x55, 0x55), 17.2


def balise(parent, nom, **attributs):
    e = OxmlElement(nom)
    for k, v in attributs.items():
        e.set(qn("w:" + k), str(v))
    parent.append(e)
    return e


def style(doc, nom, taille, avant, apres, couleur=None, gras=None, suivant=False):
    s = doc.styles[nom]
    s.font.name, s.font.size = "Calibri", Pt(taille)
    for x in s.element.rPr.findall(qn("w:spacing")):  # pas d'espacement entre les lettres
        s.element.rPr.remove(x)
    polices = s.element.get_or_add_rPr().get_or_add_rFonts()
    for a in [a for a in polices.attrib if a.endswith("Theme")]:
        del polices.attrib[a]
    for a in ("ascii", "hAnsi", "cs", "eastAsia"):
        polices.set(qn("w:" + a), "Calibri")
    if couleur is not None:
        s.font.color.rgb = couleur
    if gras is not None:
        s.font.bold = gras
    f = s.paragraph_format
    f.space_before, f.space_after, f.keep_with_next = Pt(avant), Pt(apres), suivant
    return s


def champ(p, code):
    for genre in ("begin", None, "separate", "texte", "end"):
        r = p.add_run()._r
        if genre is None:
            i = balise(r, "w:instrText"); i.set(qn("xml:space"), "preserve"); i.text = code
        elif genre == "texte":
            balise(r, "w:t").text = "1"
        else:
            balise(r, "w:fldChar", fldCharType=genre)


def remplir(p, noeud, gras=False, italique=False):
    """Copie le texte en gardant gras, italique et sauts de ligne."""
    def ecrire(t, g, i):
        t = (t or "").replace("\n", " ")
        if t:
            r = p.add_run(t); r.bold, r.italic = g or None, i or None
    ecrire((noeud.text or "").lstrip("\n"), gras, italique)
    for e in noeud:
        if e.tag == "br":
            p.add_run().add_break()
        else:
            remplir(p, e, gras or e.tag == "b", italique or e.tag == "i")
        ecrire((e.tail or "").lstrip("\n") if e.tag == "br" else e.tail, gras, italique)


def tableau(doc, noeud):
    lignes = noeud.xpath(".//tr")
    texte = [[" ".join(c.itertext()) for c in l] for l in lignes]
    n = len(lignes[0])
    # largeur proportionnelle au contenu : plus long mot de l'en-tete, plus longue cellule du corps
    poids = [max(max(len(m) for m in texte[0][j].replace("\u00a0", " ").split()) + 4, min(max(len(l[j]) for l in texte[1:]), 48) + 1, 5) for j in range(n)]
    larg = [LARGEUR * w / sum(poids) for w in poids]
    t = doc.add_table(len(lignes), n)
    t.alignment, t.autofit = WD_TABLE_ALIGNMENT.CENTER, False
    for j, w in enumerate(larg):
        t.columns[j].width = Cm(w)
    marges = balise(t._tbl.tblPr, "w:tblCellMar")
    for cote in ("left", "right"):
        balise(marges, "w:" + cote, w=60, type="dxa")
    t._tbl.tblPr.find(qn("w:tblLook")).addprevious(marges)
    for i, l in enumerate(lignes):
        pr = t.rows[i]._tr.get_or_add_trPr()
        balise(pr, "w:cantSplit")
        if i == 0:
            balise(pr, "w:tblHeader")
        for j, c in enumerate(l):
            cel = t.cell(i, j); cel.width = Cm(larg[j])
            tc = cel._tc.get_or_add_tcPr()
            balise(balise(tc, "w:tcBorders"), "w:bottom", val="single", sz=10 if i == 0 else 4, color="00594F" if i == 0 else "D5DAD9")
            if l.get("class") == "g":
                balise(tc, "w:shd", val="clear", color="auto", fill="FBF1E6")
            p = cel.paragraphs[0]
            p.style = doc.styles["Cellule"]
            remplir(p, c, gras=i == 0 or l.get("class") == "g")


def convertir(source, sortie, auteurs):
    racine = html.fromstring(source)
    doc = Document()
    s = doc.sections[0]
    s.page_width, s.page_height = Cm(21), Cm(29.7)
    s.left_margin = s.right_margin = Cm(1.9); s.top_margin = s.bottom_margin = Cm(1.9)
    style(doc, "Normal", 11, 0, 6).paragraph_format.line_spacing = 1.1
    balise(doc.styles["Normal"].element.get_or_add_rPr(), "w:lang", val="fr-FR", eastAsia="fr-FR")
    style(doc, "Title", 21, 0, 4, VERT, True, True)
    bord = doc.styles["Title"].element.pPr.find(qn("w:pBdr"))
    if bord is not None:
        doc.styles["Title"].element.pPr.remove(bord)
    style(doc, "Subtitle", 11, 0, 10, GRIS, False).font.italic = False
    style(doc, "Heading 1", 14, 14, 4, VERT, True, True)
    style(doc, "Heading 2", 12, 10, 3, RGBColor(0x22, 0x22, 0x22), True, True)
    style(doc, "Caption", 9.5, 2, 9, GRIS, False)
    for nom in ("List Bullet", "List Number"):
        st = style(doc, nom, 11, 0, 3)
        for x in st.element.pPr.findall(qn("w:contextualSpacing")):
            st.element.pPr.remove(x)
    for nom, taille, avant, apres, suivant in (("Encadré", 11, 0, 0, False), ("Formule", 11, 3, 7, False), ("Cellule", 9, 2, 2, True), ("Référence", 10, 0, 3, False)):
        doc.styles.add_style(nom, 1).base_style = doc.styles["Normal"]
        style(doc, nom, taille, avant, apres, suivant=suivant)
    enc = doc.styles["Encadré"].element.get_or_add_pPr()
    bords = balise(enc, "w:pBdr")
    for cote in ("top", "left", "bottom", "right"):
        balise(bords, "w:" + cote, val="single", sz=4, space=6, color="EEF6F4")
    balise(enc, "w:shd", val="clear", color="auto", fill="EEF6F4")
    # ordre impose par le schema : pBdr et shd avant spacing
    for e in [e for e in enc if e.tag in (qn("w:spacing"), qn("w:ind"), qn("w:jc"))]:
        enc.remove(e); enc.append(e)
    doc.styles["Encadré"].paragraph_format.left_indent = doc.styles["Encadré"].paragraph_format.right_indent = Cm(0.25)
    doc.styles["Encadré"].paragraph_format.line_spacing = 1.15
    doc.styles["Formule"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.styles["Formule"].font.italic = True
    doc.styles["Cellule"].paragraph_format.line_spacing = 1.0
    doc.styles["Référence"].paragraph_format.left_indent = Cm(0.6)
    doc.styles["Référence"].paragraph_format.first_line_indent = Cm(-0.6)

    def par(noeud, nom):
        p = doc.add_paragraph(style=nom); remplir(p, noeud); return p

    for e in racine.find("body"):
        cl = e.get("class") or ""
        if e.tag in ("h1", "h2", "h3"):
            par(e, {"h1": "Title", "h2": "Heading 1", "h3": "Heading 2"}[e.tag])
        elif e.tag == "p":
            par(e, {"meta": "Subtitle", "leg": "Caption", "eq": "Formule"}.get(cl, "Normal"))
        elif e.tag == "div":
            ps = list(e)
            for i, x in enumerate(ps):
                p = par(x, "Encadré")
                p.paragraph_format.space_after = Pt(10 if i == len(ps) - 1 else 5)
        elif e.tag in ("ul", "ol"):
            for x in e:
                par(x, "Référence" if cl == "ref" else "List Bullet" if e.tag == "ul" else "List Number")
        elif e.tag == "table":
            tableau(doc, e)
        elif e.tag == "figure":
            img, leg = e.find("img"), e.find("figcaption")
            chemin = urllib.request.url2pathname(urllib.parse.urlparse(img.get("src")).path)
            p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.keep_with_next, p.paragraph_format.space_after = True, Pt(2)
            part = float(img.get("style").split("width:")[1].rstrip("%;")) / 100
            im = p.add_run().add_picture(chemin, width=Cm(LARGEUR * part))
            im._inline.docPr.set("descr", leg.text_content())
            par(leg, "Caption")

    p = s.footer.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    champ(p, "PAGE"); p.add_run(" / "); champ(p, "NUMPAGES")
    doc.settings.element.find(qn("w:zoom")).set(qn("w:percent"), "100")
    c = doc.core_properties
    c.title, c.author, c.language, c.comments = racine.findtext(".//title"), auteurs, "fr-FR", ""
    doc.save(str(sortie))
