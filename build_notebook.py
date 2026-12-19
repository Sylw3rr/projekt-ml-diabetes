# Tworzy analiza_diabetes.ipynb. Uruchom: python build_notebook.py, potem jupyter nbconvert --execute.
import nbformat as nbf

md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
cells = [
md("""# Diabetes: przewidywanie postępu cukrzycy
Zbiór Diabetes (Efron i in., 2004) jest dostępny w scikit-learn. Ma 442 pacjentów i 10 cech zmierzonych na początku badania. Zmienna `target` mierzy postęp choroby po roku, więc jest to zadanie regresji."""),
code("""import json
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib.pyplot as plt, seaborn as sns
from sklearn.datasets import load_diabetes
from sklearn.model_selection import train_test_split, KFold, cross_validate
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.dummy import DummyRegressor
from sklearn.linear_model import LinearRegression, RidgeCV, LassoCV
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error

INK, CORAL = "#1B2A41", "#E4572E"  # paleta raportu
sns.set_theme(style="ticks", palette=[INK, CORAL, "#7A8B99"], rc={
    "font.family": ["Bahnschrift", "DejaVu Sans"],  # Bahnschrift jest w Windows; w Colab spadnie na DejaVu
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.titlelocation": "left", "axes.titleweight": "bold", "axes.edgecolor": "#7A8B99"})
Path("figures").mkdir(exist_ok=True)
RS = 42

def save(name):
    plt.tight_layout(); plt.savefig(f"figures/{name}.png", dpi=150); plt.show()

def scores(y_true, y_pred):
    return {"R2": r2_score(y_true, y_pred), "RMSE": mean_squared_error(y_true, y_pred) ** 0.5,
            "MAE": mean_absolute_error(y_true, y_pred)}"""),
md("""## 1. Wczytanie danych
Bierzemy wersję nieskalowaną (`scaled=False`), bo domyślna jest już wycentrowana i chcemy przygotować dane sami. Skróty s1 do s6 zamieniamy na nazwy badań krwi."""),
code("""df = load_diabetes(as_frame=True, scaled=False).frame.rename(
    columns={"s1": "tc", "s2": "ldl", "s3": "hdl", "s4": "tch", "s5": "ltg", "s6": "glu"})
print(df.shape)
df.head()"""),
md("""Cechy: `age` wiek, `sex` płeć (kody 1 i 2), `bmi`, `bp` średnie ciśnienie krwi, `tc` cholesterol całkowity, `ldl` i `hdl` frakcje cholesterolu, `tch` stosunek cholesterolu całkowitego do HDL, `ltg` logarytm stężenia trójglicerydów, `glu` glukoza. `target` przyjmuje wartości od 25 do 346."""),
md("## 2. Pre-processing"),
code("""print("Braki danych:", df.isna().sum().sum(), "| duplikaty:", df.duplicated().sum())
df.describe().T.round(1)"""),
code("""# Wartości odstające wg reguły 1,5*IQR. Zostawiamy je: to realne pomiary, a dotyczą 31 z 442 pacjentów.
num = df.drop(columns=["sex", "target"])
q1, q3 = num.quantile(.25), num.quantile(.75)
outliers = ((num < q1 - 1.5 * (q3 - q1)) | (num > q3 + 1.5 * (q3 - q1))).sum()
print(outliers.to_string())
plt.figure(figsize=(10, 4))
sns.boxplot(data=(num - num.mean()) / num.std(), orient="h", color="#C9D1D9", flierprops={"markeredgecolor": CORAL})
plt.title("Cechy po standaryzacji"); save("boxplot")"""),
code("""df["sex"] = (df["sex"] == 2).astype(int)  # zmienna binarna, wystarczy 0/1
X, y = df.drop(columns="target"), df["target"]
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=RS)
print("Train:", X_train.shape, "Test:", X_test.shape)"""),
md("""Standaryzacja siedzi w pipeline razem z modelem. Średnie i odchylenia liczone są wtedy tylko na danych treningowych, także w każdej fałdzie walidacji krzyżowej, więc zbiór testowy nie przecieka do treningu."""),
md("## 3. Powiązania i wzorce"),
code("""fig, ax = plt.subplots(1, 2, figsize=(11, 4))
sns.histplot(y, kde=True, ax=ax[0]); ax[0].set_title("Rozkład zmiennej celu")
sns.scatterplot(x=df["bmi"], y=y, ax=ax[1]); ax[1].set_title("BMI a postęp choroby")
save("target_bmi")
print("Skośność target:", round(y.skew(), 2))"""),
code("""corr = df.corr()
plt.figure(figsize=(9, 7))
sns.heatmap(corr, annot=True, fmt=".2f", cmap=sns.blend_palette([INK, "#F7F5F0", CORAL], as_cmap=True), center=0)
plt.title("Macierz korelacji Pearsona"); save("corr")
corr["target"].drop("target").sort_values(ascending=False).round(2)"""),
md("""Z postępem choroby najmocniej korelują `bmi` (0,59), `ltg` (0,57) i `bp` (0,44). `hdl` koreluje ujemnie (-0,39). Wiek i płeć mają słaby związek z celem.

Niektóre cechy mierzą prawie to samo: `tc` i `ldl` mają korelację 0,90, a `hdl` i `tch` -0,74. W zwykłej regresji liniowej daje to niestabilne współczynniki, dlatego porównujemy ją z Ridge i Lasso. Lasso przy okazji zeruje cechy, które nic nie wnoszą, więc selekcję cech zostawiamy jemu zamiast ustalać próg korelacji ręcznie.

Rozkład celu jest prawoskośny (0,44), ale bez skrajnych wartości, więc go nie transformujemy."""),
md("""## 4. Porównanie modeli
Każdy model oceniamy 5-krotną walidacją krzyżową na zbiorze treningowym. Dummy zawsze zwraca średnią i wyznacza poziom, który trzeba pobić. Regresja liniowa, Ridge i Lasso sprawdzają, czy wystarczą zależności liniowe. Random Forest i Gradient Boosting sprawdzają, czy coś dają nieliniowości i interakcje.

Metryki: R² mówi, jaką część zmienności wyjaśnia model, RMSE i MAE podają błąd w jednostkach celu (RMSE mocniej karze duże pomyłki)."""),
code("""cv = KFold(5, shuffle=True, random_state=RS)
alphas = np.logspace(-3, 3, 50)
models = {
    "Dummy (średnia)": DummyRegressor(),
    "Regresja liniowa": make_pipeline(StandardScaler(), LinearRegression()),
    "Ridge": make_pipeline(StandardScaler(), RidgeCV(alphas=alphas)),
    "Lasso": make_pipeline(StandardScaler(), LassoCV(alphas=alphas, cv=5, random_state=RS)),
    "Random Forest": RandomForestRegressor(n_estimators=300, min_samples_leaf=5, random_state=RS),
    "Gradient Boosting": GradientBoostingRegressor(n_estimators=150, learning_rate=0.05, max_depth=2, random_state=RS),
}
rows = []
for name, m in models.items():
    s = cross_validate(m, X_train, y_train, cv=cv,
                       scoring=("r2", "neg_root_mean_squared_error", "neg_mean_absolute_error"))
    rows.append({"model": name, "R2": s["test_r2"].mean(), "R2_std": s["test_r2"].std(),
                 "RMSE": -s["test_neg_root_mean_squared_error"].mean(),
                 "MAE": -s["test_neg_mean_absolute_error"].mean()})
cv_res = pd.DataFrame(rows).set_index("model").round(3)
cv_res["R2"].plot.barh(xerr=cv_res["R2_std"], figsize=(7, 4), color=INK)
plt.xlabel("R² (5-fold CV)"); plt.ylabel(""); save("cv_compare")
cv_res"""),
md("""Trzy modele liniowe mają R² około 0,48 i różnią się o mniej niż jedno odchylenie standardowe. Modele drzewiaste wypadają gorzej (0,43). Na model końcowy bierzemy Lasso: wynik ma taki sam jak pozostałe modele liniowe, a jego współczynniki od razu pokazują, które cechy można pominąć."""),
md("## 5. Model końcowy na zbiorze testowym"),
code("""final = models["Lasso"].fit(X_train, y_train)
pred = final.predict(X_test)
base = models["Dummy (średnia)"].fit(X_train, y_train).predict(X_test)
test = pd.DataFrame({"Lasso": scores(y_test, pred), "Dummy": scores(y_test, base)}).T.round(3)
print("alpha:", round(final[-1].alpha_, 3))
test"""),
code("""fig, ax = plt.subplots(1, 2, figsize=(11, 4.5))
ax[0].scatter(y_test, pred, alpha=.7); ax[0].plot([25, 346], [25, 346], color=CORAL, ls="--")
ax[0].set(xlabel="Wartość rzeczywista", ylabel="Predykcja", title="Predykcja a rzeczywistość")
ax[1].scatter(pred, y_test - pred, alpha=.7); ax[1].axhline(0, color=CORAL, ls="--")
ax[1].set(xlabel="Predykcja", ylabel="Reszta", title="Reszty")
save("pred_resid")"""),
code("""coef = pd.Series(final[-1].coef_, index=X.columns).sort_values() + 0.0  # +0.0 zamienia -0.0 na 0.0
coef.plot.barh(figsize=(7, 4.5), color=np.where(coef > 0, CORAL, INK))
plt.axvline(0, color="#7A8B99", lw=.8); plt.title("Współczynniki Lasso (cechy standaryzowane)"); save("coef")
coef.round(2)"""),
code("""json.dump({"alpha": final[-1].alpha_, "cv": cv_res.reset_index().to_dict("records"),
           "test": test.reset_index(names="model").to_dict("records"),
           "coef": coef.round(2).to_dict(), "corr": corr["target"].drop("target").round(2).to_dict(),
           "outliers": outliers.to_dict()},
          open("results.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)"""),
md("""## 6. Wnioski
Lasso wyjaśnia na zbiorze testowym 47% zmienności postępu choroby i myli się średnio o 43 jednostki. Model zwracający średnią myli się o 64. Lepszego wyniku trudno oczekiwać, bo dziesięć pomiarów z wizyty wstępnej nie mówi nic o leczeniu, diecie ani genetyce, a te też wpływają na przebieg choroby.

Drzewa decyzyjne nie pomogły. Zależności w danych są w przybliżeniu liniowe, a 353 obserwacje treningowe to za mało, żeby złożony model znalazł coś więcej.

Postęp choroby najbardziej zwiększają BMI, trójglicerydy i ciśnienie krwi, a zmniejsza go HDL. Płeć ma umiarkowany wpływ, ale zbiór nie podaje, który kod oznacza którą płeć. Wiek po uwzględnieniu pozostałych cech nie zmienia prognozy, a `ldl` i `tch` Lasso wyzerowało, bo ich informację niosą już `tc` i `hdl`.

Reszty skupiają się wokół zera, ale dla wysokich predykcji ich rozrzut rośnie i model zaniża największe wartości. Wynik warto by sprawdzić na innej populacji pacjentów i na większej próbie."""),
]
nbf.write(nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}}),
          "analiza_diabetes.ipynb")
