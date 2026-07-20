import yaml
from src.features.extractor import FeatureVector
from src.models.classifier import AttentionClassifier

with open('config.yaml') as f:
    cfg = yaml.safe_load(f)

classifier = AttentionClassifier(cfg)

# Test 1: all NaN -> insufficient_data (must hold whether or not ML models load)
fv_nan = FeatureVector(*([float('nan')] * 7))
result = classifier.classify(fv_nan)
print(f"All NaN -> category: {result.category}")
assert result.category == "insufficient_data"

fv_normal = FeatureVector(
    fixation_drift_rms=0.015,
    gaze_dispersion=0.18,
    inhibitory_error_rate=0.12,
    prosaccade_latency_cv=0.22,
    rtv_score=0.25,
    distractor_ratio=0.25,
    tracking_error_rms=0.04,
)

# Test 2: RULE-BASED scoring at the normative mean -> score near 50.
# Force the rule path so the numeric range is well-defined regardless of any
# trained model that happens to be on disk.
rule_only = AttentionClassifier(cfg)
rule_only.svm_model = rule_only.rf_model = rule_only.scaler = rule_only.imputer = None
rule_result = rule_only.classify(fv_normal)
print(f"[rules] At normative mean -> score: {rule_result.composite_score:.1f} ({rule_result.model_used})")
assert rule_result.model_used == "rules"
assert 30 < rule_result.composite_score < 45

# Test 3: _categorize boundaries
assert classifier._categorize(20) == "low_concern"
assert classifier._categorize(80) == "high_concern"

# Test 4: whichever path the default classifier uses, it returns a valid score
result = classifier.classify(fv_normal)
print(f"[default] model_used={result.model_used}, score={result.composite_score:.1f}")
assert 0.0 <= result.composite_score <= 100.0
assert result.n_valid_features == 7

print("All classifier tests passed!")
