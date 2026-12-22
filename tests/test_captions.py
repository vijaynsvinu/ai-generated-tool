from pipeline.captions import digits

def run(text):
    return " ".join(w["word"] for w in digits([{"word": w, "start": i, "end": i + 1} for i, w in enumerate(text.split())]))

def test_number_words_become_digits():
    assert run("Total: four hundred forty thousand kilometers.") == "Total: 440,000 kilometers."
    assert run("Twenty folds: a hundred and five meters.") == "20 folds: 105 meters."
    assert run("The Moon is three hundred eighty four thousand.") == "The Moon is 384,000."
    assert run("Ten folds: ten centimeters.") == "10 folds: 10 centimeters."

def test_non_numbers_stay():
    assert run("one more fold, a tenth of a millimeter and then") == "one more fold, a tenth of a millimeter and then"


def test_spoken_decimals_become_one_number():
    def W(t): return [{"word": w, "start": i, "end": i + 1} for i, w in enumerate(t.split())]
    assert [x["word"] for x in digits(W("multiply by two point four five gigahertz, and"))][2:4] == ["2.45", "gigahertz,"]
    assert [x["word"] for x in digits(W("are twelve point two centimetres"))][1:3] == ["12.2", "centimetres"]
    assert [x["word"] for x in digits(W("about six point one centimetres."))][1] == "6.1"
    assert [x["word"] for x in digits(W("one point three million"))] == ["1.3 million"]


def test_spoken_years_are_written_as_years():
    from pipeline.captions import digits
    def t(s): return [w["word"] for w in digits([{"word": x, "start": i, "end": i + .5} for i, x in enumerate(s.split())])]
    assert t("in eighteen sixteen it") == ["in", "1816", "it"]
    assert t("nineteen eighty four") == ["1984"]
    assert t("twenty five degrees") == ["25", "degrees"]
