# Diabetes: przewidywanie postępu cukrzycy

Projekt zaliczeniowy z uczenia maszynowego. Na zbiorze Diabetes ze scikit-learn (442 pacjentów, 10 cech) przewidujemy postęp choroby po roku. Model końcowy to Lasso: na zbiorze testowym R² = 0,47 i MAE = 43 (model zwracający średnią ma MAE = 64).

## Pliki

- `analiza_diabetes.ipynb`: cała analiza z wynikami (pre-processing, korelacje, porównanie 6 modeli, ocena na zbiorze testowym).
- `Raport_Diabetes.pdf`, `Raport_Diabetes.docx`: raport.
- `build_notebook.py`: tworzy notebook.
- `make_report.py`: tworzy raport z `results.json` i `figures/`, które zapisuje notebook.

## Uruchomienie

```
pip install scikit-learn pandas matplotlib seaborn nbformat nbconvert ipykernel python-docx docx2pdf
python build_notebook.py
jupyter nbconvert --to notebook --execute --inplace analiza_diabetes.ipynb
python make_report.py
```

PDF powstaje przez MS Word (docx2pdf). Bez Worda skrypt zapisze tylko DOCX. Notebook działa też w Google Colab.
