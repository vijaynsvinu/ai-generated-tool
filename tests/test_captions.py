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


def test_fast_captions_take_words_from_the_next_one():
    from pipeline.captions import steady, chunk
    w = lambda word, s, e: {"word": word, "start": s, "end": e}
    words = [w("and", 0.0, 0.12), w("with", 0.14, 0.28), w("no", 0.3, 0.42), w("rain", 0.46, 0.8), w("up", 0.85, 1.0), w("there.", 1.02, 1.5)]
    gs = steady(chunk(words, maxw=3), 3)
    assert [" ".join(x["word"] for x in g) for g in gs] == ["and with no rain", "up there."]
    slow = [w("one", 0.0, 0.5), w("two", 0.6, 1.1), w("three", 1.2, 1.7), w("four", 1.8, 2.3)]
    assert len(steady(chunk(slow, maxw=3), 3)) == 2                     # slow speech is left alone


def test_words_with_no_time_are_spread_and_a_comma_does_not_split_a_number():
    from pipeline.captions import spread, digits
    w = lambda word, s, e: {"word": word, "start": s, "end": e}
    out = spread([w("zero", 1.0, 1.0), w("and", 1.0, 1.0), w("that's", 1.0, 1.0), w("true", 1.0, 3.0), w("of", 3.0, 3.3)])
    assert all(x["end"] - x["start"] > 0.3 for x in out[:4]) and out[3]["end"] == 3.0 and out[4]["start"] == 3.0
    words = [w(x, i, i + .5) for i, x in enumerate("one in a hundred and fifteen thousand, six hundred.".split())]
    assert [x["word"] for x in digits(words)][-1] == "115,600."
    words = [w(x, i, i + .5) for i, x in enumerate("about ten thousand, two people".split())]
    assert [x["word"] for x in digits(words)] == ["about", "10,000,", "2", "people"]
