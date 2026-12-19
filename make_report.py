# Tworzy Raport_Diabetes.docx (i PDF, jeśli jest MS Word) z results.json i figures/ zapisanych przez notebook.
import json
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

INK, CORAL, MUTED, PAPER = "1B2A41", "E4572E", "7A8B99", "F3F1EC"  # ta sama paleta co wykresy
HEAD, BODY = "Bahnschrift", "Georgia"

r = json.load(open("results.json", encoding="utf-8"))
d = Document()
p = d.add_paragraph
n_fig = n_sec = 0
pl = lambda v, k=2: f"{v:.{k}f}".replace(".", ",")  # polski przecinek dziesiętny

for s in d.sections:
    s.page_width, s.page_height = Cm(21), Cm(29.7)
    s.top_margin, s.bottom_margin, s.left_margin, s.right_margin = Cm(2), Cm(2), Cm(2.4), Cm(2.4)
normal = d.styles["Normal"]
normal.font.name, normal.font.size, normal.font.color.rgb = BODY, Pt(10.5), RGBColor.from_string("2B2B2B")
normal.paragraph_format.space_after, normal.paragraph_format.line_spacing = Pt(7), 1.2

def run(par, text, size=None, color=INK, bold=False, font=HEAD):
    x = par.add_run(text); x.font.name, x.bold = font, bold
    x.font.color.rgb = RGBColor.from_string(color)
    if size: x.font.size = Pt(size)
    return x

def shade(cell, color):
    tc = cell._tc.get_or_add_tcPr(); sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear"); sh.set(qn("w:fill"), color); tc.append(sh)

def border(el, side, color, size=8):
    # el: paragraf (pPr) albo komórka (tcPr); size w 1/8 pt
    is_par = hasattr(el, "_p")
    pr = el._p.get_or_add_pPr() if is_par else el._tc.get_or_add_tcPr()
    tag = "w:pBdr" if is_par else "w:tcBorders"
    box = pr.find(qn(tag))
    if box is None:  # schemat OOXML wymaga kolejności: obramowanie przed cieniowaniem, odstępami itd.
        box = OxmlElement(tag)
        after = (["w:shd", "w:tabs", "w:spacing", "w:ind", "w:jc", "w:rPr"] if is_par
                 else ["w:shd", "w:noWrap", "w:tcMar", "w:vAlign"])
        pr.insert_element_before(box, *after)
    b = OxmlElement(f"w:{side}")
    for k, v in {"val": "single", "sz": str(size), "space": "4" if is_par else "0", "color": color}.items(): b.set(qn(f"w:{k}"), v)
    box.append(b)

def h(text):
    global n_sec
    n_sec += 1
    par = p(); par.paragraph_format.space_before, par.paragraph_format.space_after = Pt(18), Pt(8)
    par.paragraph_format.keep_with_next = True
    par.paragraph_format.page_break_before = n_sec == 1  # pierwsza sekcja od nowej strony, bez pustej strony po okładce
    run(par, f"{n_sec:02d}  ", 17, CORAL, True); run(par, text.upper(), 17, INK, True)
    border(par, "bottom", INK, 6)

def fig(name, caption, w=15):
    global n_fig
    n_fig += 1
    d.add_picture(f"figures/{name}.png", width=Cm(w))
    d.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    d.paragraphs[-1].paragraph_format.keep_with_next = True
    c = p(); c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run(c, f"RYS. {n_fig}   ", 8.5, CORAL, True); run(c, caption, 8.5, MUTED)

def table(header, rows):
    t = d.add_table(rows=1, cols=len(header)); t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for c, h_ in zip(t.rows[0].cells, header):
        shade(c, INK); run(c.paragraphs[0], h_, 9, "FFFFFF", True)
    for i, row in enumerate(rows):
        for c, v in zip(t.add_row().cells, row):
            if i % 2: shade(c, PAPER)
            run(c.paragraphs[0], v if isinstance(v, str) else pl(v, 3), 9.5, INK, font=BODY if isinstance(v, str) else HEAD)
    for c in t.rows[-1].cells: border(c, "bottom", CORAL, 12)
    p()

def callout(title, text):
    c = d.add_table(rows=1, cols=1).cell(0, 0); shade(c, "FBEDE8"); border(c, "left", CORAL, 36)
    run(c.paragraphs[0], title.upper(), 9, CORAL, True)
    run(c.add_paragraph(), text, 10.5, INK, font=BODY)
    p()

lasso, dummy = r["test"]
coef = r["coef"]

# Strona tytułowa: ciemny blok z tytułem, pod nim trzy kafelki z liczbami
cover = d.add_table(rows=1, cols=1).cell(0, 0); shade(cover, INK)
cp = cover.paragraphs[0]; cp.paragraph_format.space_before = Pt(60)
run(cp, "PROJEKT ZALICZENIOWY  /  UCZENIE MASZYNOWE", 9, CORAL, True)
run(cover.add_paragraph(), "Diabetes", 54, "FFFFFF", True)
run(cover.add_paragraph(), "Przewidywanie postępu cukrzycy\nz dziesięciu pomiarów wstępnych", 18, "C9D1D9")
cover.add_paragraph().paragraph_format.space_after = Pt(50)
p()
kpi = d.add_table(rows=1, cols=3)
for c, (num, lab) in zip(kpi.rows[0].cells, [("442", "pacjentów w zbiorze"), (pl(lasso["R2"]), "R² na zbiorze testowym"),
                                             (f"{lasso['MAE']:.0f}", "średni błąd (MAE) wobec 64\nmodelu bazowego")]):
    shade(c, PAPER); border(c, "top", CORAL, 24)
    run(c.paragraphs[0], num, 34, INK, True); run(c.add_paragraph(), lab, 9, MUTED)
p().paragraph_format.space_after = Pt(60)
meta = p()
for lab, val in [("AUTORZY", "........................................\n........................................"),
                 ("KOD", "analiza_diabetes.ipynb  ·  Python 3.12, pandas, scikit-learn, matplotlib, seaborn"),
                 ("DANE", "Efron i in. (2004), scikit-learn load_diabetes")]:
    run(meta, lab + "\n", 8.5, CORAL, True); run(meta, val + "\n\n", 10, INK)

# Stopka z numerem strony (pole PAGE)
f = d.sections[0].footer.paragraphs[0]; border(f, "top", MUTED, 4)
f.paragraph_format.tab_stops.add_tab_stop(Cm(16.2), 2)  # 2 = do prawej
run(f, "DIABETES  ·  ANALIZA REGRESJI\t\t"  # 1. tab trafia w domyślny środkowy stop stylu Footer
    , 8, MUTED, True)
fld = OxmlElement("w:fldSimple"); fld.set(qn("w:instr"), "PAGE"); r_ = OxmlElement("w:r"); t_ = OxmlElement("w:t")
t_.text = "1"; r_.append(t_); fld.append(r_); f._p.append(fld)

h("Dane i cel")
p("Zbiór Diabetes pochodzi z pracy Efrona i współautorów (2004) i jest dostępny w scikit-learn. Obejmuje 442 pacjentów "
  "z cukrzycą. Na początku badania zmierzono u nich wiek, płeć, BMI, średnie ciśnienie krwi i sześć parametrów krwi: "
  "cholesterol całkowity (tc), LDL, HDL, stosunek cholesterolu całkowitego do HDL (tch), logarytm stężenia "
  "trójglicerydów (ltg) i glukozę (glu). Rok później oceniono postęp choroby liczbą od 25 do 346.")
p("Chcemy przewidzieć tę liczbę z pomiarów wstępnych i sprawdzić, które z nich mają na nią największy wpływ. "
  "Zmienna celu jest ciągła, więc budujemy model regresji.")

h("Przygotowanie danych")
p("Wczytaliśmy wersję nieskalowaną (scaled=False), bo domyślna jest już znormalizowana. W danych nie ma braków ani "
  "duplikatów, a wszystkie kolumny są liczbowe.")
out = ", ".join(f"{k} {v}" for k, v in r["outliers"].items() if v)
p(f"Reguła 1,5·IQR wskazała wartości odstające w siedmiu cechach ({out}). Zostawiliśmy je, bo to realne wyniki badań, "
  "a dotyczą 31 z 442 pacjentów, więc ich usunięcie wyraźnie zmniejszyłoby zbiór.")
p("Płeć zapisana jako 1 i 2 dostała kody 0 i 1. Dane podzieliliśmy losowo na część treningową (353 pacjentów, 80%) "
  "i testową (89 pacjentów). Standaryzacja jest częścią pipeline'u razem z modelem, więc średnie i odchylenia liczymy "
  "tylko na danych treningowych i zbiór testowy nie wpływa na trening. Bez skalowania kara w Ridge i Lasso "
  "zależałaby od jednostek, w jakich zapisano cechy.")
fig("boxplot", "Rozkład cech po standaryzacji")

h("Powiązania między cechami")
fig("target_bmi", "Rozkład zmiennej celu i jej zależność od BMI")
fig("corr", "Macierz korelacji Pearsona", 13)
c = r["corr"]
p(f"Postęp choroby najsilniej korelował z BMI ({pl(c['bmi'])}), trójglicerydami ({pl(c['ltg'])}) i ciśnieniem "
  f"({pl(c['bp'])}). Cholesterol HDL korelował ujemnie ({pl(c['hdl'])}). Wiek ({pl(c['age'])}) i płeć "
  f"({pl(c['sex'])}) były z celem związane słabo.")
p("Niektóre cechy mierzą niemal to samo: korelacja tc z ldl wynosi 0,90, a hdl z tch -0,74. W zwykłej regresji "
  "liniowej powoduje to niestabilne współczynniki. Dlatego porównaliśmy ją z Ridge i Lasso, a wyboru cech nie "
  "robiliśmy ręcznie. Lasso samo zeruje współczynniki cech, które nie poprawiają wyniku w walidacji krzyżowej.")

h("Metody i narzędzia")
p("Kod napisaliśmy w Pythonie w Jupyter Notebooku, który działa też w Google Colab. Do danych użyliśmy pandas, do "
  "wykresów matplotlib i seaborn, do modeli scikit-learn. Ta ostatnia biblioteka daje jeden interfejs dla wszystkich "
  "modeli, pipeline łączący skalowanie z modelem i gotową walidację krzyżową.")
p("Modele porównaliśmy 5-krotną walidacją krzyżową na zbiorze treningowym. Przy 353 obserwacjach wynik pojedynczego "
  "podziału za bardzo zależy od losowania. Zbiór testowy wykorzystaliśmy raz, do oceny modelu końcowego. Mierzyliśmy "
  "R² (jaką część zmienności wyjaśnia model), RMSE i MAE (błąd w jednostkach celu; RMSE mocniej karze duże pomyłki).")

h("Modele")
p("Model Dummy zawsze zwraca średnią z treningu i wyznacza poziom, który trzeba pobić. Regresja liniowa, Ridge "
  "(kara L2) i Lasso (kara L1) sprawdzają, czy wystarczą zależności liniowe. Ridge i Lasso dobierają siłę kary "
  "walidacją krzyżową. Random Forest i Gradient Boosting to zespoły drzew decyzyjnych, które mogą uchwycić "
  "nieliniowości i interakcje między cechami.")
table(["Model", "R²", "odch. std R²", "RMSE", "MAE"],
      [(x["model"], x["R2"], x["R2_std"], x["RMSE"], x["MAE"]) for x in r["cv"]])
fig("cv_compare", "R² modeli w 5-krotnej walidacji krzyżowej", 12)
p("Trzy modele liniowe osiągnęły R² około 0,48, a różnice między nimi są mniejsze niż odchylenie standardowe wyniku. "
  "Modele drzewiaste wypadły gorzej, około 0,43. Wybraliśmy Lasso "
  f"(α = {pl(r['alpha'])}): dorównuje pozostałym modelom liniowym, a jego współczynniki od razu pokazują, "
  "które cechy można pominąć.")

h("Ocena modelu")
table(["Model (zbiór testowy)", "R²", "RMSE", "MAE"],
      [(x["model"], x["R2"], x["RMSE"], x["MAE"]) for x in r["test"]])
p(f"Na zbiorze testowym Lasso wyjaśnia {lasso['R2']*100:.0f}% zmienności postępu choroby, a jego średni "
  f"błąd bezwzględny (MAE) wynosi {lasso['MAE']:.0f}. Dla modelu zwracającego średnią MAE wynosi {dummy['MAE']:.0f}. Wynik testowy jest bliski "
  "wynikowi z walidacji krzyżowej, więc model się nie przeuczył.")
fig("pred_resid", "Predykcje względem wartości rzeczywistych i wykres reszt")
p("Reszty skupiają się wokół zera bez wyraźnego wzoru, ale dla wysokich predykcji ich rozrzut rośnie. Model zaniża "
  "największe wartości postępu choroby.")
fig("coef", "Współczynniki Lasso dla standaryzowanych cech", 12)
p("Współczynniki (zmiana prognozy przy wzroście cechy o jedno odchylenie standardowe): "
  + ", ".join(f"{k} {'+' if v > 0 else ''}{pl(v, 1)}" for k, v in sorted(coef.items(), key=lambda kv: -abs(kv[1]))) + ". "
  "Lasso wyzerowało ldl i tch, bo ich informację niosą już tc i hdl.")

h("Wnioski")
callout("Najważniejsze", "Dziesięć pomiarów z wizyty wstępnej pozwala przewidzieć mniej więcej połowę zmienności postępu cukrzycy po roku. "
  "Reszta zależy prawdopodobnie od czynników, których w danych nie ma, na przykład leczenia, diety i genetyki.")
p("Postęp choroby najbardziej zwiększają BMI, trójglicerydy i ciśnienie krwi, a zmniejsza go HDL. Płeć ma "
  "umiarkowany wpływ, ale zbiór nie podaje, który kod oznacza którą płeć. Wiek po uwzględnieniu pozostałych cech "
  "nie zmienia prognozy.")
p("Modele drzewiaste nie poprawiły wyniku. Zależności są w przybliżeniu liniowe, a 353 obserwacje treningowe to za "
  "mało, żeby bardziej złożony model coś na tym zyskał. Wnioski dotyczą jednej populacji i małej próby. Kolejnym "
  "krokiem byłoby sprawdzenie modelu na danych z innego ośrodka i dodanie cech interakcji, np. BMI razy ciśnienie.")

h("Bibliografia")
for ref in ["Efron B., Hastie T., Johnstone I., Tibshirani R. (2004). Least Angle Regression. Annals of Statistics 32(2), 407-499.",
            "Pedregosa F. i in. (2011). Scikit-learn: Machine Learning in Python. JMLR 12, 2825-2830.",
            "Dokumentacja scikit-learn, Diabetes dataset: https://scikit-learn.org/stable/datasets/toy_dataset.html"]:
    run(p(style="List Number"), ref, 9, MUTED, font=BODY)
d.save("Raport_Diabetes.docx")
try:
    from docx2pdf import convert
    convert("Raport_Diabetes.docx", "Raport_Diabetes.pdf")
except Exception as e:  # docx2pdf rzuca wyjątek przy zamykaniu Worda nawet po udanej konwersji
    print("docx2pdf:", e)
