import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

def ask_llm(prompt, max_tokens=500, temperature=0.4):
    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[{"role": "user", "content": prompt}],
        temperature=temperature,
        max_tokens=max_tokens
    )
    return response.choices[0].message.content


def explain_topic(topic):
    return ask_llm(
        f"Explain the topic '{topic}' in simple terms with examples.",
        max_tokens=300
    )


def generate_mock_questions(topics):
    return ask_llm(
        f"""
You are a Python interviewer.
Ask exactly 5 Python interview questions based on:
{', '.join(topics)}
""",
        max_tokens=600,
        temperature=0.3
    )


def evaluate_interview_answers(topics, questions, answers):
    return ask_llm(
        f"""
Topics: {', '.join(topics)}
Questions: {questions}
Answers: {answers}

Give strengths, improvements, and tips.
""",
        max_tokens=500
    )


def free_learn(query):
    return ask_llm(
        f"Explain clearly with examples:\n{query}",
        max_tokens=500
    )
