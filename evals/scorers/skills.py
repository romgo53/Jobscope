from src.extract.tools import normalize_skill


def precision_recall(predicted: list[str], expected: list[str]) -> tuple[float, float]:

    clean_pred = {name.lower() for name in normalize_skill(predicted)}
    clean_exp = {name.lower() for name in normalize_skill(expected)}
    if clean_exp == clean_pred:
        return (1.0, 1.0)
    if clean_pred and not clean_exp:
        return (0.0, 1.0)
    elif not clean_pred and clean_exp:
        return (1.0, 0.0)
    correct_pred = sum(1 for pred in clean_pred if pred in clean_exp)
    precision = correct_pred / len(clean_pred)
    recall = correct_pred / len(clean_exp)
    return (precision, recall)
