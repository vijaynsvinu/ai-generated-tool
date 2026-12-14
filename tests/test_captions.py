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
