
#from src.agents.EU_agent import create_extraction_graph
#from src.agents.EU_agent import run_extraction
#from src.agents.Switzerland_agent import create_scraper_graph
from src.utils.paths import SWISS_URL, CANADA_URL, DOWNLOAD_DIR, DATA_DIR
from src.agents.Canada_agent import create_scraper_graph

if __name__ == "__main__":


    #EU Page
    """
    print("="*60)
    print("CLAUDE VISION TABLE EXTRACTION WITH LANGGRAPH")
    print("="*60)
    
    # Initial state
    initial_state = {
        "pages_to_process": list(range(463, 468)),  # Pages 463-467
        "current_page": None,
        "all_dataframes": [],
        "errors": [],
        "total_pages": 5,
        "temp_image": None,
        "image_data": None,
        "csv_text": None
    }
    
    # Create and run graph
    app = create_extraction_graph()
    
    try:
        final_state = app.invoke(
            initial_state,
            config={"recursion_limit": 50}
        )
        print("\n✓ Workflow completed!")
        
    except Exception as e:
        print(f"\n✗ Workflow failed: {e}")
        import traceback
        traceback.print_exc()

    """
    #Switzerland Page

    """Execute the LangGraph workflow"""
    """
    # Initialize state
    initial_state = {
        "url": SWISS_URL,
        "driver": None,
        "html_content": "",
        "tariff_link": "",
        "tariff_html": "",
        "tables": [],
        "subset_tables": [],
        "details_pages": [],
        "error": ""
    }
    
    # Create and run graph
    app = create_scraper_graph()

    try:
        final_state = app.invoke(initial_state)
        print(final_state["html_content"])
        print(final_state["tariff_link"])
    except Exception as e:
        print(f"an Exception {e} occured!")
    """
    #Cananada Page
    
    """Execute the LangGraph workflow"""
    
    # Initialize state
    initial_state = {
        "url": CANADA_URL,
        "driver": None,
        "html_content": "",
        "tariff_link": "",
        "tariff_html": "",
        "tables": [],
        "subset_tables": [],
        "details_pages": [],
        "error": ""
    }
    
    # Create and run graph
    app = create_scraper_graph()

    try:
        final_state = app.invoke(initial_state)
        print(final_state["tables"])
    except Exception as e:
        print(f"an Exception {e} occured!")

