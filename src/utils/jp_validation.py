import sys
from pathlib import Path
import pandas as pd

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from src.utils.paths import VALIDATION_DATA_DIR
from src.utils.paths import EVAL_DIR

countries_dict = {"japan": "jp"}

#set the country to check
country_to_check = "japan"

#model to check in evaluation
model = "gemini-flash"


def get_validation_data_set(country):
    """this function returns the relevant validation dataset"""
    path = Path(VALIDATION_DATA_DIR)
    excel_files = list(path.glob("*.xlsx"))

    relevant_path = []

    for file_path in excel_files:
        if countries_dict[country] in file_path.name:
            relevant_path.append(file_path)


    df = pd.read_excel(relevant_path[0])

    return df

validation_df = get_validation_data_set(country_to_check)



def get_eval_data_set(country, model, n ):
    """this function should return the last n eval filepaths"""

    path = Path(EVAL_DIR)
    excel_files = list(path.glob("*xlsx"))

    relevant_path = [
        f for f in excel_files 
        if countries_dict[country] in f.name and model in f.name
    ]
    #sort the relevant_paths
    relevant_path = sorted(relevant_path, key=lambda x: x.name, reverse=True)
 
    #filter out the last n paths
    relevant_path = relevant_path[0:n]

    return relevant_path

#eventually n has to be adapted
eval_paths = get_eval_data_set(country_to_check, model, 2)



def quick_average_evaluation(validation_df, agent_files):
    """Schnelle Durchschnitts-Evaluation"""
    
    results = []
    gt_counts = []
    pred_counts = []
    
    for agent_file in agent_files:
        pred = pd.read_excel(agent_file)
        gt_codes = set(validation_df['HS_Code'].astype(str).str.strip())
        pred_codes = set(pred['HS_Code'].astype(str).str.strip())
        extra_codes = pred_codes - gt_codes
        missing_codes = gt_codes - pred_codes

        correct = len(gt_codes & pred_codes)
        precision = correct / len(pred_codes) if len(pred_codes) > 0 else 0
        recall = correct / len(gt_codes) if len(gt_codes) > 0 else 0
        f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
        
        results.append({"precision": precision, "recall": recall, "f1": f1})
        gt_counts.append(len(gt_codes))
        pred_counts.append(len(pred_codes))
        
        print(f"this is the result of {results}")
        print(f"this is the agent file: {agent_file}")
        print(f"this are extra codes: {extra_codes}")
        print(f"this are missing codes: {missing_codes}")
    
    avg = {
        "precision": sum(r['precision'] for r in results) / len(results),
        "recall": sum(r['recall'] for r in results) / len(results),
        "f1": sum(r['f1'] for r in results) / len(results),
        "avg_gt_codes": sum(gt_counts) / len(gt_counts),
        "avg_pred_codes": sum(pred_counts) / len(pred_counts)
    }
    
    print(f"\nAverage over {len(agent_files)} runs:")
    print(f"Avg GT Codes:     {avg['avg_gt_codes']:.1f}")
    print(f"Avg Pred Codes:   {avg['avg_pred_codes']:.1f}")
    print(f"Precision: {avg['precision']*100:.2f}%")
    print(f"Recall:    {avg['recall']*100:.2f}%")
    print(f"F1-Score:  {avg['f1']*100:.2f}%")
    
    return avg

validation = quick_average_evaluation(validation_df, eval_paths)
print(validation)