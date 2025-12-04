import json
from sentence_transformers import SentenceTransformer, util

# Load dataset
with open("loan_chatbot_training.json", "r", encoding="utf-8") as f:
    data = json.load(f)

questions = [item["question"] for item in data]
answers = [item["answer"] for item in data]

# Load embedding model
model = SentenceTransformer("all-MiniLM-L6-v2")

# Encode questions
question_embeddings = model.encode(questions, convert_to_tensor=True)

def chatbot(user_input):
    # Encode user input
    user_embedding = model.encode(user_input, convert_to_tensor=True)
    
    # Compute similarity
    similarity = util.cos_sim(user_embedding, question_embeddings)
    
    # Find best match
    best_index = similarity.argmax().item()
    best_score = similarity[0][best_index].item()
    
    # Confidence threshold
    if best_score < 0.35:
        return "I'm not sure about that. Please contact the admin for further assistance."
    
    return answers[best_index]

# Chat loop
print("HIAns Support Bot is ready!")
while True:
    user_input = input("You: ")
    if user_input.lower() in ["exit", "quit", "stop"]:
        print("Bot: Goodbye!")
        break
    print("Bot:", chatbot(user_input))
