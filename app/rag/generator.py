
import re

import torch
from transformers import AutoTokenizer, AutoModelForCausalLM


MODEL_NAME = "Qwen/Qwen2.5-0.5B-Instruct"

FALLBACK = (
    "The information was not found in the provided policies."
)


# Load tokenizer and language model
tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
model = AutoModelForCausalLM.from_pretrained(MODEL_NAME)

model.eval()

print("Qwen model loaded successfully")


def fix_common_spacing_errors(text):
    """Fix common word-concatenation and punctuation spacing errors."""

    replacements = {
        r"\bfromtheir\b": "from their",
        r"\btotheir\b": "to their",
        r"\btheirmanager\b": "their manager",
        r"\bmanagerat\b": "manager at",
        r"\bmanagerbefore\b": "manager before",
        r"\bthemanager\b": "the manager",
        r"\bintothe\b": "into the",
        r"\bfollowingcalendar\b": "following calendar",
        r"\batleast\b": "at least",
        r"\b3-dayadvance\b": "3-day advance",
        r"\b3-daynotice\b": "3-day notice",
        r"\bworkingremotely\b": "working remotely",
        r"\bstandardworkinghours\b": "standard working hours",
        r"\bannualleave\b": "annual leave",
        r"\bsickleave\b": "sick leave",
        r"\bemergencyleave\b": "emergency leave",
        r"\bcarryforward\b": "carry forward",
        r"\bworkinghours\b": "working hours",
        r"\bavailableduring\b": "available during",
        r"\bpersonalinformation\b": "personal information",
        r"\bpurchaseapproval\b": "Purchase Approval",
        r"\bdisciplinaryaction\b": "disciplinary action",
        r"\bconfidentialcompany\b": "confidential company",
        r"\bviolationscan\b": "violations can",
        r"\bseriousmisconduct\b": "serious misconduct",
    }

    for pattern, replacement in replacements.items():
        text = re.sub(
            pattern,
            replacement,
            text,
            flags=re.IGNORECASE,
        )

    # Add a space after punctuation when needed.
    text = re.sub(
        r"([,:;.!?])(?=[A-Za-z])",
        r"\1 ",
        text,
    )

    # Normalize repeated spaces and tabs without removing newlines.
    text = re.sub(r"[ \t]+", " ", text)

    # Trim each line while preserving line breaks and bullets.
    text = "\n".join(
        line.strip()
        for line in text.splitlines()
    )

    return text.strip()


def generate_answer(context, question):
    """
    Generate a policy-grounded answer using the supplied context.
    Returns an answer string, not a dictionary.
    """

    if not context or not context.strip():
        return FALLBACK

    messages = [
        {
            "role": "system",
            "content": (
                "You are an enterprise policy assistant. "
                "Answer using only the supplied policy context. "
                "Never invent facts, numbers, deadlines, requirements, "
                "or exceptions. "
                "If the requested information is not supported by the "
                "context, return exactly: "
                f"{FALLBACK} "
                "Answer all parts of the question when supported. "
                "Preserve policy conditions and exceptions. "
                "For leave questions, distinguish annual leave, sick leave, "
                "emergency leave, and carry-forward leave when relevant. "
                "For a general leave entitlement question, interpret leave "
                "as annual leave unless another type is specified. "
                "Use concise, grammatically correct sentences. "
                "Use normal spaces between words. "
                "Use bullet points for multiple requirements. "
                "Do not repeat information or contradict yourself. "
                "Avoid duplicate bullet points and repeated sentences. "
                "Finish each sentence and do not stop mid-sentence."
            ),
        },
        {
            "role": "user",
            "content": (
                f"POLICY CONTEXT:\n{context}\n\n"
                f"QUESTION:\n{question}\n\n"
                "Answer clearly and concisely. "
                "Use only facts supported by the policy context."
            ),
        },
    ]

    # Format the conversation for Qwen.
    prompt = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True,
    )

    inputs = tokenizer(
        prompt,
        return_tensors="pt",
    )

    # Generate the answer.
    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=250,
            do_sample=False,
            repetition_penalty=1.15,
            no_repeat_ngram_size=3,
            pad_token_id=tokenizer.eos_token_id,
            eos_token_id=tokenizer.eos_token_id,
        )

    # Decode only newly generated tokens.
    generated_tokens = outputs[
        0, inputs["input_ids"].shape[1]:
    ]

    answer = tokenizer.decode(
        generated_tokens,
        skip_special_tokens=True,
    ).strip()

    if not answer:
        return FALLBACK

    # Clean the generated answer.
    answer = fix_common_spacing_errors(answer)

    return answer
