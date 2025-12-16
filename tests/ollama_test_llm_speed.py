
import ollama
import time

def test_mistral_simple():
    """Simple test with timing"""
    
    print("="*60)
    print("TESTING LOCAL MISTRAL MODEL")
    print("="*60)
    
    # Your question
    question = "What is the capital of Switzerland?"
    
    print(f"\n📝 Question: {question}")
    print("\n⏳ Generating response...\n")
    
    # Start timer
    start_time = time.time()
    
    # Call Mistral
    response = ollama.chat(
        model='llama3',  # oder 'mistral:7b', je nach Installation
        messages=[
            {
                'role': 'user',
                'content': question
            }
        ]
    )
    
    # Stop timer
    end_time = time.time()
    elapsed = end_time - start_time
    
    # Extract answer
    answer = response['message']['content']
    
    # Results
    print("="*60)
    print("RESULTS")
    print("="*60)
    print(f"\n💬 Answer:\n{answer}")
    print(f"\n⏱️  Response time: {elapsed:.2f} seconds")
    print(f"\n📊 Words per second: {len(answer.split()) / elapsed:.2f}")
    print("="*60)


if __name__ == "__main__":
    test_mistral_simple()

