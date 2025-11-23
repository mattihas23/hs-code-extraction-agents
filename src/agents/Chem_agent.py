from pathlib import Path
from dotenv import load_dotenv
import os
from typing import TypedDict
from langgraph.graph import StateGraph, END
from langchain_community.tools.tavily_search import TavilySearchResults
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage

# Paths
BASEPATH = Path(__file__).resolve().parent
ENVPATH = BASEPATH.parent.parent / ".env"

# Load environment
load_dotenv(dotenv_path=ENVPATH)

tavily_key = os.environ.get("TAVILY_API_KEY")
anthropic_key = os.environ.get("ANTHROPIC_API_KEY")

if not tavily_key or not anthropic_key:
    raise ValueError("API keys not found!")

print(f"✓ Keys loaded")

# ==========================================
# STATE DEFINITION WITH ALL PARAMETERS
# ==========================================

class ShoppingState(TypedDict):
    """State for shopping comparison agent with location and shipping"""
    # Search parameters
    product: str
    quantity: str
    quality: str
    availability: str
    location: str           # NEU: z.B. "Switzerland", "Germany", "near Zurich"
    shipping_priority: str  # NEU: z.B. "minimize cost", "free shipping preferred", "any"
    
    # Search results
    price_results: str
    supplier_results: str
    delivery_results: str
    shipping_cost_results: str  # NEU
    
    # Final output
    final_recommendation: str
    error: str

# ==========================================
# NODES
# ==========================================

def search_prices_node(state: ShoppingState) -> dict:
    """Search for prices with location preference"""
    product = state["product"]
    quantity = state["quantity"]
    quality = state["quality"]
    location = state["location"]
    
    try:
        print(f"\n{'='*60}")
        print(f"Node 1: Searching prices near {location}...")
        print(f"  Product: {product}")
        print(f"  Quantity: {quantity}")
        print(f"  Quality: {quality}")
        print(f"{'='*60}")
        
        search = TavilySearchResults(api_key=tavily_key, max_results=5)
        
        # Query mit Standort
        query = f"buy {product} {quantity} {quality} supplier near {location} Switzerland Germany Austria price"
        
        results = search.invoke({"query": query})
        
        formatted = "\n\n".join([
            f"Source {i+1}: {r.get('url', 'N/A')}\n{r.get('content', 'N/A')}"
            for i, r in enumerate(results)
        ])
        
        print(f"✓ Found {len(results)} price sources")
        
        return {"price_results": formatted}
        
    except Exception as e:
        error = f"Price search error: {e}"
        print(f"✗ {error}")
        return {"error": error}

def search_shipping_costs_node(state: ShoppingState) -> dict:
    """Search for shipping costs to Switzerland"""
    product = state["product"]
    quantity = state["quantity"]
    location = state["location"]
    shipping_priority = state["shipping_priority"]
    
    try:
        print(f"\n{'='*60}")
        print(f"Node 2: Searching shipping costs to {location}...")
        print(f"  Priority: {shipping_priority}")
        print(f"{'='*60}")
        
        search = TavilySearchResults(api_key=tavily_key, max_results=5)
        
        # Query für Versandkosten
        if "minimize" in shipping_priority.lower():
            query = f"{product} shipping cost to {location} cheap affordable low cost delivery {quantity}"
        elif "free" in shipping_priority.lower():
            query = f"{product} free shipping to {location} no delivery fee {quantity}"
        else:
            query = f"{product} shipping cost to {location} delivery fee Switzerland {quantity}"
        
        results = search.invoke({"query": query})
        
        formatted = "\n\n".join([
            f"Source {i+1}: {r.get('url', 'N/A')}\n{r.get('content', 'N/A')}"
            for i, r in enumerate(results)
        ])
        
        print(f"✓ Found {len(results)} shipping cost sources")
        
        return {"shipping_cost_results": formatted}
        
    except Exception as e:
        error = f"Shipping cost search error: {e}"
        print(f"✗ {error}")
        return {"error": error}

def search_delivery_node(state: ShoppingState) -> dict:
    """Search for delivery with location consideration"""
    product = state["product"]
    availability = state["availability"]
    quantity = state["quantity"]
    location = state["location"]
    
    try:
        print(f"\n{'='*60}")
        print(f"Node 3: Searching delivery to {location}...")
        print(f"  Required: {availability}")
        print(f"{'='*60}")
        
        search = TavilySearchResults(api_key=tavily_key, max_results=5)
        
        # Query mit Standort und Verfügbarkeit
        if "asap" in availability.lower() or "schnell" in availability.lower():
            query = f"{product} {quantity} express delivery to {location} Switzerland fast shipping"
        elif "week" in availability.lower():
            query = f"{product} {quantity} delivery to {location} 1 week Switzerland"
        else:
            query = f"{product} {quantity} delivery time to {location} Switzerland"
        
        results = search.invoke({"query": query})
        
        formatted = "\n\n".join([
            f"Source {i+1}: {r.get('url', 'N/A')}\n{r.get('content', 'N/A')}"
            for i, r in enumerate(results)
        ])
        
        print(f"✓ Found {len(results)} delivery sources")
        
        return {"delivery_results": formatted}
        
    except Exception as e:
        error = f"Delivery search error: {e}"
        print(f"✗ {error}")
        return {"error": error}

def search_suppliers_node(state: ShoppingState) -> dict:
    """Search for suppliers near location"""
    product = state["product"]
    quality = state["quality"]
    quantity = state["quantity"]
    location = state["location"]
    
    try:
        print(f"\n{'='*60}")
        print(f"Node 4: Searching suppliers near {location}...")
        print(f"{'='*60}")
        
        search = TavilySearchResults(api_key=tavily_key, max_results=5)
        
        # Query für lokale/nahe Lieferanten
        query = f"{product} supplier {quality} {quantity} Switzerland Germany Austria near {location} chemicals"
        
        results = search.invoke({"query": query})
        
        formatted = "\n\n".join([
            f"Source {i+1}: {r.get('url', 'N/A')}\n{r.get('content', 'N/A')}"
            for i, r in enumerate(results)
        ])
        
        print(f"✓ Found {len(results)} supplier sources")
        
        return {"supplier_results": formatted}
        
    except Exception as e:
        error = f"Supplier search error: {e}"
        print(f"✗ {error}")
        return {"error": error}

def analyze_and_recommend_node(state: ShoppingState) -> dict:
    """Analyze with location and shipping cost focus"""
    
    try:
        print(f"\n{'='*60}")
        print(f"Node 5: Creating location-optimized recommendation...")
        print(f"{'='*60}")
        
        llm = ChatAnthropic(
            model="claude-3-5-haiku-20241022",
            max_tokens=4000,
            anthropic_api_key=anthropic_key
        )
        
        prompt = f"""Based on the search results, provide a location-optimized shopping recommendation.

CUSTOMER REQUIREMENTS:
- Product: {state['product']}
- Quantity: {state['quantity']}
- Quality/Purity: {state['quality']}
- Availability needed: {state['availability']}
- Location: {state['location']} (IMPORTANT: Prioritize closest suppliers!)
- Shipping preference: {state['shipping_priority']}

PRICE & SUPPLIER INFORMATION:
{state.get('price_results', 'No data')}

SHIPPING COST INFORMATION:
{state.get('shipping_cost_results', 'No data')}

DELIVERY INFORMATION:
{state.get('delivery_results', 'No data')}

SUPPLIER LOCATIONS:
{state.get('supplier_results', 'No data')}

Please provide a LOCATION-OPTIMIZED recommendation:

1. **Top 3 Suppliers CLOSEST to {state['location']}**
   For each supplier rank by:
   - Geographic proximity to {state['location']} (MOST IMPORTANT!)
   - Distance estimate (km from Switzerland/Zurich)
   - Country location
   
   Then provide:
   - Website name and URL
   - Supplier location (city, country)
   - Distance from {state['location']}
   - Product price for {state['quantity']}
   - Shipping cost to {state['location']}
   - TOTAL COST (product + shipping)
   - Delivery time to {state['location']}
   - Quality grade ({state['quality']} available?)
   - ✓ if meets all requirements

2. **Best Overall Option**
   - Recommended #1 choice
   - Why it's best: proximity + price + quality
   - Total cost breakdown:
     * Product: €X
     * Shipping: €Y
     * TOTAL: €Z
   - Estimated delivery time

3. **Geographic Analysis**
   - Closest supplier found (distance)
   - Swiss suppliers available? (if any)
   - German/Austrian suppliers nearby
   - Import considerations for Switzerland

4. **Shipping Cost Comparison**
   - Cheapest shipping option
   - Most expensive shipping option
   - Average shipping cost
   - Free shipping options (if available)
   - Shipping from neighbor countries vs. distant

5. **Total Cost Ranking**
   Rank suppliers by TOTAL COST (product + shipping):
   1. Supplier A: €X total (€Y product + €Z shipping)
   2. Supplier B: €X total (€Y product + €Z shipping)
   3. Supplier C: €X total (€Y product + €Z shipping)

6. **Delivery Timeline to {state['location']}**
   - Can "{state['availability']}" requirement be met?
   - Fastest option (with estimated days)
   - Standard delivery times

7. **Quality & Shipping Priority Check**
   - Quality {state['quality']}: Available? ✓/✗
   - Shipping goal "{state['shipping_priority']}": Achieved? ✓/✗
   - Certifications for Swiss import

8. **Special Considerations for Switzerland**
   - Customs/duty implications
   - Hazmat shipping regulations
   - Required certifications
   - Swiss-approved suppliers (if applicable)

Format clearly with sections, bold headers, and highlight best options with ✓."""
        
        response = llm.invoke([HumanMessage(content=prompt)])
        recommendation = response.content
        
        print(f"✓ Location-optimized recommendation generated")
        
        return {"final_recommendation": recommendation}
        
    except Exception as e:
        error = f"Analysis error: {e}"
        print(f"✗ {error}")
        return {"error": error, "final_recommendation": "Analysis failed"}

# ==========================================
# GRAPH DEFINITION
# ==========================================

def create_shopping_agent():
    """Create location-aware shopping agent"""
    
    workflow = StateGraph(ShoppingState)
    
    # Add nodes
    workflow.add_node("search_prices", search_prices_node)
    workflow.add_node("search_shipping", search_shipping_costs_node)
    workflow.add_node("search_delivery", search_delivery_node)
    workflow.add_node("search_suppliers", search_suppliers_node)
    workflow.add_node("analyze", analyze_and_recommend_node)
    
    # Define flow
    workflow.set_entry_point("search_prices")
    workflow.add_edge("search_prices", "search_shipping")
    workflow.add_edge("search_shipping", "search_delivery")
    workflow.add_edge("search_delivery", "search_suppliers")
    workflow.add_edge("search_suppliers", "analyze")
    workflow.add_edge("analyze", END)
    
    return workflow.compile()

# ==========================================
# MAIN EXECUTION
# ==========================================

if __name__ == "__main__":
    print("\n" + "="*60)
    print("LOCATION-AWARE SHOPPING AGENT")
    print("="*60)
    
    # ==========================================
    # PARAMETER CONFIGURATION - HIER ANPASSEN!
    # ==========================================
    
    initial_state = {
        "product": "Methanol",
        "quantity": "1L",
        "quality": "99.9%",
        "availability": "within 1 week",
        
        # NEU: Location & Shipping
        "location": "Switzerland (Zurich area)",  # Ändere: "Switzerland", "near Basel", "Geneva"
        "shipping_priority": "minimize cost",      # Ändere: "minimize cost", "free shipping preferred", "any"
        
    
        "price_results": "",
        "supplier_results": "",
        "delivery_results": "",
        "shipping_cost_results": "",
        "final_recommendation": "",
        "error": ""
    }
    
    print(f"\nSearch Parameters:")
    print(f"  Product: {initial_state['product']}")
    print(f"  Quantity: {initial_state['quantity']}")
    print(f"  Quality: {initial_state['quality']}")
    print(f"  Availability: {initial_state['availability']}")
    print(f"  📍 Location: {initial_state['location']}")
    print(f"  📦 Shipping: {initial_state['shipping_priority']}")
    
    # Create agent
    app = create_shopping_agent()
    
    # Save diagram
    try:
        app.get_graph().draw_mermaid_png(
            output_file_path=BASEPATH / "location_aware_shopping_workflow.png"
        )
        print("\n✓ Workflow diagram saved")
    except:
        pass
    
    # Execute
    try:
        final_state = app.invoke(initial_state)
        
        print("\n" + "="*60)
        print("LOCATION-OPTIMIZED RECOMMENDATION")
        print("="*60)
        print(final_state["final_recommendation"])
        print("="*60)
        
        if final_state.get("error"):
            print(f"\n⚠ Errors: {final_state['error']}")
        
    except Exception as e:
        print(f"\n✗ Agent failed: {e}")
        import traceback
        traceback.print_exc()