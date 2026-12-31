import csv, pathlib
D = pathlib.Path(__file__).resolve().parent.parent / "data"

def adult():
    c = "age workclass x education x marital occupation relationship race sex x x hours country x".split()
    keep = [i for i, n in enumerate(c) if n != "x"]; rows = []
    for f in ("adult.data", "adult.test"):
        for r in csv.reader(open(D / "adult" / f), skipinitialspace=True):
            if len(r) == 15: rows.append(tuple(r[i] for i in keep))
    return [c[i] for i in keep], rows

def bank():
    rows = list(csv.reader(open(D / "bank/bank-full.csv"), delimiter=";")); keep = [0, 1, 2, 3, 4, 5, 6, 7]
    return [rows[0][i] for i in keep], [tuple(r[i] for i in keep) for r in rows[1:]]

def credit():
    import xlrd
    s = xlrd.open_workbook(next((D / "credit").glob("*.xls"))).sheet_by_index(0); keep = [1, 2, 3, 4, 5, 6, 7, 12]
    return [str(s.cell_value(1, i)) for i in keep], [tuple(str(s.cell_value(r, i)) for i in keep) for r in range(2, s.nrows)]

def diabetes():
    r = csv.DictReader(open(D / "diabetes/diabetic_data.csv")); keep = "race gender age admission_type_id time_in_hospital payer_code medical_specialty num_medications".split()
    return keep, [tuple(x[c] for c in keep) for x in r]

def kdd():
    keep = {0: "age", 1: "class of worker", 3: "occupation", 4: "education", 7: "marital", 10: "race", 12: "sex", 34: "country", 39: "weeks worked"}
    rows = [r for f in ("census-income.data", "census-income.test") for r in csv.reader(open(D / "kdd" / f), skipinitialspace=True) if len(r) == 42]
    return list(keep.values()), [tuple(r[i] for i in keep) for r in rows]
