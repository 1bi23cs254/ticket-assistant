from pathlib import Path

import joblib

MODEL_PATH = Path(__file__).resolve().parent.parent / \
    "models" / "queue_model.joblib"


class TicketClassifier:
    """Loads the trained queue model and predicts the queue for a ticket."""

    def __init__(self, model_path: Path = MODEL_PATH):
        self._model = joblib.load(model_path)

    def predict(self, subject: str | None, body: str) -> tuple[str, float]:
        # Build the text exactly as we did in training: subject + " " + body
        text = f"{subject or ''} {body}".strip()
        probabilities = self._model.predict_proba([text])[0]
        best = probabilities.argmax()
        return str(self._model.classes_[best]), float(probabilities[best])
