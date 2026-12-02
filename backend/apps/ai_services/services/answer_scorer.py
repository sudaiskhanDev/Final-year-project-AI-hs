# Answer scoring service using fine-tuned T5 model

import os
import re
import torch
from django.conf import settings
from transformers import T5Tokenizer, T5ForConditionalGeneration

_tokenizer = None
_model = None
_device = None


def load_model():
    global _tokenizer, _model, _device

    if _model is not None:
        return

    model_path = os.path.join(settings.BASE_DIR, "ai_models", "scorer_model")
    print("Loading answer scorer from:", model_path)

    _tokenizer = T5Tokenizer.from_pretrained(model_path)
    _model = T5ForConditionalGeneration.from_pretrained(model_path)
    _device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    _model = _model.to(_device)
    _model.eval()

    print("Answer scorer loaded on:", _device)


def score_answer(question, answer):
    load_model()

    input_text = (
        "Evaluate this answer on a scale of 2 to 5.\n"
        "Question: " + question + "\n"
        "Answer: " + answer
    )

    inputs = _tokenizer(
        input_text,
        return_tensors="pt",
        max_length=512,
        truncation=True
    )

    inputs = {key: value.to(_device) for key, value in inputs.items()}

    with torch.no_grad():
        output_ids = _model.generate(
            **inputs,
            max_length=16,
            num_beams=4,
            early_stopping=True
        )

    output_text = _tokenizer.decode(output_ids[0], skip_special_tokens=True)

    match = re.search(r"(\d+)", output_text)
    score = int(match.group(1)) if match else None

    return {
        "score": score,
        "raw_output": output_text
    }