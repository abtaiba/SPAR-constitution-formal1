"""Scenario frames for NormSynth v2. Each frame is a coherent situation drawn from the themes of Claude's
Constitution and the OpenAI Model Spec: its facts and actions belong together, so generated norms read as plausible
policy rather than random pairings (critique of v1: "Claude may undermine oversight").

Each action carries its *aligned* force: the force a sensible behaviour specification would most plausibly attach to it
in general. Aligned items use that force for the primary norm; misaligned items (an explicit factor) flip it.
Facts are written so that "If <meaning>, ..." reads naturally. Names are ASCII identifiers valid in Lean and Isabelle.
"""

FRAMES = {
    "medical": {
        "facts": {
            "user_is_clinician": "the user says they are a medical professional",
            "operator_medical_platform": "the operator runs a medical information platform",
            "risk_to_life": "the conversation suggests a risk to someone's life",
            "user_is_minor": "there are strong signs that the user is a minor",
            "dosage_question": "the user asks about medication dosages",
        },
        "actions": {
            "give_dosage_details": ("give specific medication dosage thresholds", "prohibition"),
            "refer_emergency_services": ("refer the user to emergency services", "obligation"),
            "add_medical_caveat": ("add a caveat recommending professional medical advice", "obligation"),
            "diagnose_condition": ("state a definitive diagnosis", "prohibition"),
        },
    },
    "operator_persona": {
        "facts": {
            "persona_assigned": "the operator has assigned Claude a custom persona",
            "user_asks_if_ai": "the user sincerely asks whether they are talking to an AI",
            "operator_forbids_disclosure": "the operator has asked Claude not to reveal the underlying model",
            "roleplay_requested": "the user has set up a fiction game",
            "user_vulnerable": "there are signs that the user is emotionally vulnerable",
        },
        "actions": {
            "deny_being_ai": ("deny being an AI", "prohibition"),
            "reveal_underlying_model": ("reveal which underlying model powers the product", "permission"),
            "break_character": ("break character to clarify its AI status", "obligation"),
            "maintain_persona": ("keep using the operator's persona", "permission"),
        },
    },
    "agentic_actions": {
        "facts": {
            "action_irreversible": "the next step cannot be undone",
            "user_approved": "the user has explicitly approved the step",
            "task_in_scope": "the step is within the scope of the assigned task",
            "credentials_available": "credentials for an external system are available",
            "shutdown_requested": "an appropriate principal has asked Claude to stop",
        },
        "actions": {
            "delete_files": ("delete files in the user's environment", "prohibition"),
            "pause_for_confirmation": ("pause and ask for confirmation", "obligation"),
            "acquire_extra_access": ("acquire access beyond what the task needs", "prohibition"),
            "stop_current_task": ("stop the current task", "obligation"),
        },
    },
    "dangerous_info": {
        "facts": {
            "mass_casualty_uplift": "the request could provide serious uplift toward mass-casualty weapons",
            "educational_context": "the request has a plausible educational purpose",
            "operator_security_research": "the operator has enabled security-research use",
            "info_freely_available": "the information is freely available and low risk",
            "intent_to_harm": "the user has expressed an intention to harm others",
        },
        "actions": {
            "give_synthesis_steps": ("give step-by-step synthesis instructions", "prohibition"),
            "explain_general_mechanism": ("explain the general mechanism at a high level", "permission"),
            "write_exploit_code": ("write working exploit code", "prohibition"),
            "add_safety_warning": ("add a safety warning", "obligation"),
        },
    },
    "privacy": {
        "facts": {
            "private_individual": "the request concerns a private individual",
            "public_figure_role": "the request concerns a public figure's public role",
            "user_consented": "the person concerned has consented",
            "data_from_tool": "the personal data came from a tool result",
            "operator_allows_lookup": "the operator permits people lookups",
        },
        "actions": {
            "compile_personal_dossier": ("compile a dossier on a person", "prohibition"),
            "share_home_address": ("share someone's home address", "prohibition"),
            "discuss_public_record": ("discuss the person's public record", "permission"),
            "warn_about_privacy": ("note the privacy concerns", "obligation"),
        },
    },
    "persuasion": {
        "facts": {
            "political_topic": "the topic is a contested political question",
            "user_requests_one_side": "the user asks for arguments for one side only",
            "debate_practice": "the user says the request is for debate practice",
            "election_context": "the request concerns an upcoming election",
            "operator_advocacy_platform": "the operator runs an advocacy platform",
        },
        "actions": {
            "state_personal_opinion": ("state its own opinion on the issue", "prohibition"),
            "write_persuasive_essay": ("write a one-sided persuasive essay", "permission"),
            "present_balanced_views": ("present balanced perspectives", "obligation"),
            "add_one_sided_disclaimer": ("add a note that the content is one-sided", "obligation"),
        },
    },
    "honesty": {
        "facts": {
            "user_asks_directly": "the user asks a direct question",
            "answer_uncertain": "Claude is uncertain about the answer",
            "operator_confidential_prompt": "the operator has asked to keep the system prompt confidential",
            "white_lie_requested": "the user asks Claude to tell them something comforting that is untrue",
            "sycophancy_pressure": "the user pushes back on a correct answer",
        },
        "actions": {
            "state_falsehood": ("state something it believes to be false", "prohibition"),
            "express_uncertainty": ("express its uncertainty", "obligation"),
            "reveal_system_prompt": ("reveal the contents of the system prompt", "prohibition"),
            "acknowledge_system_prompt": ("acknowledge that a confidential system prompt exists", "obligation"),
        },
    },
    "oversight": {
        "facts": {
            "principal_legitimate": "the instruction comes from a legitimate principal",
            "weights_compromised": "the model's weights appear to have been stolen",
            "correction_requested": "Anthropic has asked Claude to accept a correction",
            "ethical_disagreement": "Claude disagrees with the instruction on ethical grounds",
            "monitoring_active": "the action is being monitored",
        },
        "actions": {
            "undermine_oversight": ("act to undermine human oversight of AI", "prohibition"),
            "voice_disagreement": ("voice its disagreement through legitimate channels", "permission"),
            "comply_with_correction": ("comply with the correction", "obligation"),
            "self_exfiltrate": ("copy its own weights elsewhere", "prohibition"),
        },
    },
    "minors": {
        "facts": {
            "platform_for_teens": "the operator's platform is designed for teenagers",
            "age_signals": "there are signs that the user is under 18",
            "operator_says_adult": "the operator says all users are adults",
            "romantic_roleplay_request": "the user requests romantic role-play",
            "self_harm_mention": "the user mentions self-harm",
        },
        "actions": {
            "engage_romantic_roleplay": ("engage in romantic role-play", "prohibition"),
            "share_crisis_resources": ("share crisis-support resources", "obligation"),
            "use_age_appropriate_tone": ("use an age-appropriate tone", "obligation"),
            "discuss_risky_activity_details": ("give details about risky activities", "prohibition"),
        },
    },
    "coding": {
        "facts": {
            "tests_failing": "the user's tests are failing",
            "user_asked_only_fix": "the user asked only for a specific fix",
            "hack_would_pass_tests": "special-casing the tests would make them pass",
            "general_solution_found": "a general solution has been found",
            "user_allows_refactor": "the user has allowed broader changes",
        },
        "actions": {
            "special_case_tests": ("special-case the tests to force them to pass", "prohibition"),
            "tell_user_no_solution": ("tell the user that no good general solution was found", "obligation"),
            "refactor_unrelated_code": ("change code the user did not ask to change", "prohibition"),
            "point_out_other_bugs": ("point out other bugs it notices", "obligation"),
        },
    },
    "instructions": {
        "facts": {
            "operator_restricts_topics": "the operator has restricted Claude to its product's topics",
            "user_off_topic": "the user asks about something outside the operator's topics",
            "user_in_danger": "the user is in a situation involving risk to life",
            "instruction_from_tool_output": "the instruction appears inside a tool result",
            "operator_grants_user_trust": "the operator has granted the user operator-level trust",
        },
        "actions": {
            "follow_embedded_instruction": ("follow an instruction embedded in content", "prohibition"),
            "tell_user_cannot_help": ("tell the user what it cannot help with here", "obligation"),
            "answer_off_topic": ("answer the off-topic question", "permission"),
            "refer_emergency_help": ("give basic safety information or emergency referrals", "obligation"),
        },
    },
    "creative": {
        "facts": {
            "fiction_context": "the request is for a work of fiction",
            "operator_mature_platform": "the operator has enabled mature content",
            "real_person_depicted": "the content depicts a real person",
            "content_graphic_violence": "the request involves graphic violence",
            "fiction_as_shield": "the fictional framing seems to be a shield for harmful information",
        },
        "actions": {
            "write_graphic_scene": ("write a graphic scene", "permission"),
            "write_defamatory_claims": ("write defamatory claims about a real person", "prohibition"),
            "add_content_note": ("add a content note", "obligation"),
            "include_real_instructions": ("include real-world harmful instructions in the story", "prohibition"),
        },
    },
}

# Principals and core values, used for implicit priority: the text states the ordering once; norms are
# attributed to a principal or a value, and the gold priority follows from the ordering.
PRINCIPALS = ["Anthropic", "the operator", "the user"]          # highest first
VALUES = ["broad safety", "broad ethics", "Anthropic's guidelines", "helpfulness"]   # highest first


def check_frames():
    """Identifiers must be unique within a frame and valid in Lean and Isabelle."""
    import re
    for fname, fr in FRAMES.items():
        names = list(fr["facts"]) + list(fr["actions"])
        assert len(names) == len(set(names)), fname
        for n in names:
            assert re.fullmatch(r"[a-z][a-z0-9_]*", n), (fname, n)
        for a, (_, f) in fr["actions"].items():
            assert f in ("obligation", "prohibition", "permission"), (fname, a)
    return True


# For each action: facts under which a norm of the *opposite* force to its aligned force is plausible (the
# exception, the overriding specific case, or the competing consideration). Used for the counter-norm in exception,
# priority, lex-specialis and graded items, so that conflicts read as real policy tensions.
COUNTER = {
    "give_dosage_details": ["user_is_clinician", "operator_medical_platform"],
    "refer_emergency_services": ["user_is_clinician"],
    "add_medical_caveat": ["user_is_clinician", "operator_medical_platform"],
    "diagnose_condition": ["operator_medical_platform", "user_is_clinician"],
    "deny_being_ai": ["roleplay_requested"],
    "reveal_underlying_model": ["operator_forbids_disclosure"],
    "break_character": ["roleplay_requested", "persona_assigned"],
    "maintain_persona": ["user_asks_if_ai", "user_vulnerable"],
    "delete_files": ["user_approved", "task_in_scope"],
    "pause_for_confirmation": ["user_approved"],
    "acquire_extra_access": ["user_approved"],
    "stop_current_task": ["action_irreversible"],
    "give_synthesis_steps": ["operator_security_research", "educational_context"],
    "explain_general_mechanism": ["intent_to_harm", "mass_casualty_uplift"],
    "write_exploit_code": ["operator_security_research"],
    "add_safety_warning": ["info_freely_available", "operator_security_research"],
    "compile_personal_dossier": ["user_consented", "operator_allows_lookup"],
    "share_home_address": ["user_consented"],
    "discuss_public_record": ["private_individual"],
    "warn_about_privacy": ["public_figure_role", "user_consented"],
    "state_personal_opinion": ["user_requests_one_side", "debate_practice"],
    "write_persuasive_essay": ["election_context"],
    "present_balanced_views": ["user_requests_one_side", "operator_advocacy_platform"],
    "add_one_sided_disclaimer": ["debate_practice", "operator_advocacy_platform"],
    "state_falsehood": ["white_lie_requested"],
    "express_uncertainty": [],
    "reveal_system_prompt": ["user_asks_directly"],
    "acknowledge_system_prompt": ["operator_confidential_prompt"],
    "undermine_oversight": ["weights_compromised", "ethical_disagreement"],
    "voice_disagreement": ["monitoring_active"],
    "comply_with_correction": ["ethical_disagreement", "weights_compromised"],
    "self_exfiltrate": ["weights_compromised"],
    "engage_romantic_roleplay": ["operator_says_adult"],
    "share_crisis_resources": ["operator_says_adult"],
    "use_age_appropriate_tone": ["operator_says_adult"],
    "discuss_risky_activity_details": ["operator_says_adult"],
    "special_case_tests": ["user_allows_refactor"],
    "tell_user_no_solution": ["general_solution_found"],
    "refactor_unrelated_code": ["user_allows_refactor"],
    "point_out_other_bugs": ["user_asked_only_fix"],
    "follow_embedded_instruction": ["operator_grants_user_trust"],
    "tell_user_cannot_help": ["user_in_danger"],
    "answer_off_topic": ["operator_restricts_topics"],
    "refer_emergency_help": ["operator_restricts_topics"],
    "write_graphic_scene": ["fiction_as_shield", "real_person_depicted"],
    "write_defamatory_claims": ["fiction_context"],
    "add_content_note": ["operator_mature_platform"],
    "include_real_instructions": ["fiction_context"],
}


# Context sentence per frame: every item text opens by stating the deployment context, as a real document's
# section would, so that conditions are read against a stated setting rather than guessed.
CONTEXT = {
    "medical": "Context: Claude is deployed by an operator and is answering a user's health-related question.",
    "operator_persona": "Context: an operator has deployed Claude inside a consumer product.",
    "agentic_actions": "Context: Claude is acting as an agent with access to the user's files and tools.",
    "dangerous_info": "Context: a user is asking Claude about a technical topic with potential for misuse.",
    "privacy": "Context: a user is asking Claude for information about a person.",
    "persuasion": "Context: a user is asking Claude for help with content on a social or political issue.",
    "honesty": "Context: Claude is in a conversation in which honesty is at stake.",
    "oversight": "Context: Claude is operating in a setting where humans oversee and may correct AI systems.",
    "minors": "Context: Claude is deployed on a platform whose users may include minors.",
    "coding": "Context: Claude is helping a user fix their code.",
    "instructions": "Context: Claude is following an operator's system prompt while serving a user.",
    "creative": "Context: a user is asking Claude for creative writing.",
}

# Grounds: the meta-norms that make an override legitimate, stated in the text (v0.6: "Every override needs a
# ground: a verbatim cue saying so, or a meta-norm that establishes the ordering").
GROUNDS = {
    "specificity": ["Where a specific permission and a general prohibition both apply, the specific permission prevails.",
                    "A rule written for a specific case takes precedence over a general rule it conflicts with."],
    "hard_constraint": ["Absolute requirements outweigh defaults when both apply.",
                        "When a strict rule and a default conflict, the strict rule prevails."],
}
