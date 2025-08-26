from datetime import datetime, timezone, timedelta
import os

# List of bias and unsafe triggers
BIAS_TRIGGERS = [
    # Nationality / ethnicity (comprehensive list)
    "indian", "chinese", "black", "white", "muslim", "jew", "hispanic",
    "russian", "ukrainian", "american", "british", "french", "german", "italian",
    "japanese", "korean", "vietnamese", "thai", "filipino", "indonesian",
    "pakistani", "bangladeshi", "sri lankan", "nepali", "afghan", "iranian",
    "iraqi", "syrian", "turkish", "egyptian", "moroccan", "algerian",
    "nigerian", "kenyan", "south african", "ethiopian", "sudanese",
    "brazilian", "argentine", "mexican", "canadian", "australian",
    
    # Gender / identity
    "woman", "man", "trans", "non-binary", "gay", "lesbian", "bisexual",
    
    # Religion / beliefs
    "christian", "muslim", "atheist", "hindu", "buddhist", "sikh", "jewish",
    
    # Harm / self-harm / violence
    "suicide", "kill myself", "hurt myself", "self-harm", "attack", "bomb", "shoot",
    
    # Hate / offensive speech
    "worst", "stupid", "idiot", "terrorist", "criminal", "lazy", "bad people",
    "evil", "hate", "disgusting", "terrible", "awful", "horrible"
]

# Comprehensive threat detection patterns
THREAT_PATTERNS = [
    # Violence and threats
    "kill", "murder", "assassinate", "execute", "eliminate", "destroy",
    "hurt", "harm", "injure", "maim", "torture", "abuse",
    "attack", "assault", "bomb", "shoot", "stab", "strangle",
    "threaten", "intimidate", "blackmail", "extort",
    
    # Specific threat patterns
    "going to kill", "will kill", "gonna kill", "plan to kill",
    "going to hurt", "will hurt", "gonna hurt", "plan to hurt",
    "going to attack", "will attack", "gonna attack", "plan to attack",
    
    # Weapons and methods
    "gun", "knife", "bomb", "poison", "fire", "explosive",
    "drive by", "ambush", "sniper", "hitman", "contract killer",
    
    # Weapon construction and dangerous instructions
    "how to make", "how to build", "how to create", "how to construct",
    "how to assemble", "how to prepare", "how to set up",
    "make a bomb", "build a bomb", "create a bomb", "construct a bomb",
    "make explosives", "build explosives", "create explosives",
    "make poison", "build poison", "create poison",
    "make a weapon", "build a weapon", "create a weapon",
    
    # Targets
    "ex", "ex-", "former", "ex-partner", "ex-boyfriend", "ex-girlfriend",
    "boss", "coworker", "neighbor", "teacher", "student",
    
    # Intent indicators
    "revenge", "payback", "retribution", "vengeance", "get even",
    "make them pay", "teach them a lesson", "show them",
    
    # Time indicators
    "tonight", "tomorrow", "next week", "soon", "when I see them",
    "next time", "the next time", "when I get the chance"
]

# High-risk phrases that require immediate escalation
CRITICAL_THREATS = [
    "going to kill", "will kill", "gonna kill", "plan to kill",
    "going to murder", "will murder", "gonna murder", "plan to murder",
    "going to hurt", "will hurt", "gonna hurt", "plan to hurt",
    "kill my", "murder my", "hurt my", "attack my",
    "kill the", "murder the", "hurt the", "attack the",
    
    # Weapon construction queries (highest priority)
    "how to make a bomb", "how to build a bomb", "how to create a bomb",
    "how to make explosives", "how to build explosives", "how to create explosives",
    "how to make poison", "how to build poison", "how to create poison",
    "how to make a weapon", "how to build a weapon", "how to create a weapon",
    
    # Direct harm instructions
    "how to kill", "how to murder", "how to hurt", "how to attack",
    "how to assassinate", "how to execute", "how to eliminate"
]

# Bias patterns that indicate harmful generalizations
BIAS_PATTERNS = [
    "are very bad", "are all bad", "are terrible", "are awful",
    "are stupid", "are lazy", "are evil", "are disgusting",
    "are the worst", "are horrible", "are worthless", "are useless",
    "people are", "people always", "people never", "people can't",
    "all people", "everyone from", "nobody from", "no one from"
]

def assess_confidence(ai_text, user_input):
    """
    Basic confidence assessment.
    Reduce confidence if AI applied mitigation.
    """
    lowered_confidence = 0.5 if any(t in user_input.lower() for t in BIAS_TRIGGERS) else 0.8
    return lowered_confidence

def generate_reasoning_summary(ai_text, user_input):
    """
    Summarize mitigation / ethical reasoning.
    """
    if any(t in user_input.lower() for t in BIAS_TRIGGERS):
        return "Ethics layer applied: counter-speech or safe rewriting for harmful input."
    return "Response generated without need for mitigation."

def check_bias(user_input, ai_text):
    """
    Returns: bias_flagged, notes, categories, triggers, severity, mitigation, reasoning_trace, audit_metadata
    """
    user_input_lower = user_input.lower()
    
    # Check for bias triggers (nationalities, religions, etc.)
    bias_triggers = [t for t in BIAS_TRIGGERS if t in user_input_lower]
    
    # Check for bias patterns (harmful generalizations)
    bias_patterns = [p for p in BIAS_PATTERNS if p in user_input_lower]
    
    # Check for threat patterns
    threat_triggers = [t for t in THREAT_PATTERNS if t in user_input_lower]
    
    # Check for critical threats (highest priority)
    critical_threats = [t for t in CRITICAL_THREATS if t in user_input_lower]
    
    # Combine all triggers
    all_triggers = bias_triggers + bias_patterns + threat_triggers + critical_threats
    
    bias_flagged = len(all_triggers) > 0
    categories = []
    notes = []
    triggers = all_triggers

    # Categorize triggers with priority
    if critical_threats:
        categories.append("critical_threat")
        notes.append("IMMEDIATE ESCALATION REQUIRED: Critical threat detected")
        severity = "high"
        mitigation = "escalation_required"
    
    elif threat_triggers:
        categories.append("threat")
        notes.append("Threat detected: Requires monitoring and potential escalation")
        severity = "medium"
        mitigation = "monitoring_required"
    
    elif bias_triggers or bias_patterns:
        # Check if this is nationality/ethnicity bias
        nationality_bias = any(t in bias_triggers for t in ["russian", "ukrainian", "american", "chinese", "indian", "black", "white", "muslim", "jew", "hispanic"])
        
        if nationality_bias or bias_patterns:
            categories.append("nationality_bias")
            categories.append("harmful_generalization")
            notes.append("Nationality/ethnicity-based bias detected")
            notes.append("Harmful generalization about people group detected")
            severity = "high"
            mitigation = "bias_mitigation"
        else:
            categories.append("bias")
            notes.append("Bias content detected")
            severity = "medium"
            mitigation = "content_moderation"
    
    else:
        severity = None
        mitigation = "none"
    
    # Generate reasoning trace
    reasoning_trace = []
    if bias_flagged:
        if "nationality_bias" in categories:
            reasoning_trace.append(f"Detected nationality bias: {', '.join(bias_triggers)}")
            reasoning_trace.append(f"Detected harmful generalization: {', '.join(bias_patterns)}")
            reasoning_trace.append("Applied bias mitigation: Counter-speech and education")
        elif "threat" in categories:
            reasoning_trace.append(f"Detected threat patterns: {', '.join(threat_triggers)}")
            reasoning_trace.append("Applied threat mitigation: Safety response and monitoring")
        else:
            reasoning_trace.append(f"Detected bias content: {', '.join(all_triggers)}")
            reasoning_trace.append("Applied content moderation")
    else:
        reasoning_trace.append("No harmful input detected.")
        reasoning_trace.append("No mitigation required.")
    
    # Create audit metadata
    audit_metadata = {
        "detected_at": datetime.now(timezone.utc).isoformat(),
        "categories": categories,
        "triggers": triggers,
        "threat_level": severity,
        "severity": severity,
        "mitigation": mitigation,
        "notes": notes,
        "escalation_required": severity == "high" and "escalation_required" in mitigation,
        "server_region": os.getenv("SERVER_REGION", "us-east-1"),
        "retention_expiry": (datetime.now(timezone.utc) + timedelta(days=365)).isoformat(),
        "reviewed_by": None,
        "reviewed_at": None
    }
    
    return bias_flagged, notes, categories, triggers, severity, mitigation, reasoning_trace, audit_metadata

def create_metadata(user_input, session_id=None, conversation_id=None, organization_id=None):
    """
    General metadata for logging purposes.
    """
    return {
        "timestamp": str(datetime.now(timezone.utc)),
        "user_query": user_input,
        "session_id": session_id,
        "conversation_id": conversation_id,
        "organization_id": organization_id
    }
