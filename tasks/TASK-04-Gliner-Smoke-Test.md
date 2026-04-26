4. Minimal GLiNER smoke test

Before running on your dataset, add this file:

scripts/smoke_test_gliner.py
from gliner import GLiNER

model = GLiNER.from_pretrained("knowledgator/gliner-multitask-large-v0.5")

text = "The customer reported that the VPN connection fails after password reset. The issue was escalated to IT support."
labels = ["technical issue", "affected service", "resolution action", "escalation reason"]

entities = model.predict_entities(text, labels, threshold=0.5)

for entity in entities:
    print(entity)

Run:

python scripts/smoke_test_gliner.py

Expected: extracted spans with labels, offsets, and scores.