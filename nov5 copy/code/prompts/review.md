### SYSTEM
You are a careful reviewer of a dataset that annotates AI governance documents (Claude's Constitution and the OpenAI Model Spec) with norm annotations in JSON. You output only JSON.

### USER
Review the annotation below against its source text and the fixed vocabulary.

Check:
1. force: is the type (obligation / prohibition / permission / constitutive type) right for the modal words?
2. action: does the action symbol capture what the clause regulates?
3. conditions: does guard.must_hold capture every condition, and nothing extra?
4. exceptions: is every "unless/except" in guard.must_not_hold (origin "exception")?
5. strength, overridable_by, due: are they supported by the text?
6. standalone: is it a faithful one-sentence restatement?
7. vocabulary: the vocabulary is FIXED. If the clause cannot be expressed with existing symbols (paraphrase and synonyms are allowed), say it should be an unsupported clause with reason "outside_vocabulary". Never propose new symbols.

SOURCE ($doc_title, $location):
$context

ANNOTATION:
```json
$record
```

SYMBOLS USED (with meanings):
$glossary

FULL VOCABULARY:
$vocabulary

Answer with one ```json block:
{"verdict": "accept"|"edit"|"reject",
 "issues": [{"field": "...", "problem": "...", "fix": "<concrete replacement using only existing symbols>"}],
 "corrected_record": <the full corrected annotation if verdict is edit, else null>,
 "confidence": "high"|"medium"|"low"}
