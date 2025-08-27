from transformers import GPT2Tokenizer, GPT2LMHeadModel

model_name = "./fantasy_gpt2"
tokenizer = GPT2Tokenizer.from_pretrained(model_name)
model = GPT2LMHeadModel.from_pretrained(model_name)

def generate_name(players):
    input_text = f"PLAYERS: {players} → TEAMNAME:"
    inputs = tokenizer.encode(input_text, return_tensors="pt")

    outputs = model.generate(
        inputs,
        max_length=40,
        num_return_sequences=5,
        do_sample=True,
        top_k=50,
        top_p=0.95
    )

    for o in outputs:
        print(tokenizer.decode(o, skip_special_tokens=True))

generate_name("Patrick Mahomes, Travis Kelce")
