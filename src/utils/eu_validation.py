import sys
from pathlib import Path
import pandas as pd

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from src.utils.paths import VALIDATION_DATA_DIR
from src.utils.paths import EVAL_DIR

countries_dict = {"japan": "jp", "europa" : "eu"}

#set the country to check
country_to_check = "europa"

#model to check in evaluation
model = "gemini-flash"

#version of the agent
version_of_the_agent = "eu_agent_v1"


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



def get_eval_data_set(country, model, version, n ):
    """this function should return the last n eval filepaths"""

    path = Path(EVAL_DIR)
    excel_files = list(path.glob("*xlsx"))

    relevant_path = [
        f for f in excel_files 
        if countries_dict[country] in f.name and model in f.name and version in f.name
    ]
    #sort the relevant_paths
    relevant_path = sorted(relevant_path, key=lambda x: x.name, reverse=True)
 
    #filter out the last n paths
    relevant_path = relevant_path[0:n]

    return relevant_path

#eventually n has to be adapted
eval_paths = get_eval_data_set(country_to_check, model, version_of_the_agent, 3)



def quick_average_evaluation(validation_df, agent_files):
    """Schnelle Durchschnitts-Evaluation"""
    
    results = []
    gt_counts = []
    pred_counts = []
    perfectly_correct_runs = 0  # Count runs with ALL codes correct
    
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
        
        # Check if this run is perfectly correct (no missing, no extra codes)
        if len(missing_codes) == 0 and len(extra_codes) == 0:
            perfectly_correct_runs += 1
            print(f"✓ {agent_file.name}: PERFECTLY CORRECT")
        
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
        "avg_pred_codes": sum(pred_counts) / len(pred_counts),
        "perfectly_correct_runs": perfectly_correct_runs
    }
    
    print(f"\nAverage over {len(agent_files)} runs:")
    print(f"Avg GT Codes:     {avg['avg_gt_codes']:.1f}")
    print(f"Avg Pred Codes:   {avg['avg_pred_codes']:.1f}")
    print(f"Precision: {avg['precision']*100:.2f}%")
    print(f"Recall:    {avg['recall']*100:.2f}%")
    print(f"F1-Score:  {avg['f1']*100:.2f}%")
    print(f"Perfectly Correct Runs: {perfectly_correct_runs}/{len(agent_files)}")
    
    return avg

validation = quick_average_evaluation(validation_df, eval_paths)
print(validation)

# ==========================================
# EVALUATION METRICS (Mehta, 2025)
# ==========================================

# Configuration
ACCURACY = validation['f1']
AVG_COST_PER_RUN = 0.012111  # Set your average cost per run in USD
TOTAL_RUNS = len(eval_paths)
PERFECTLY_CORRECT_RUNS = validation['perfectly_correct_runs']

# Efficacy (using perfectly correct runs)
EFFICACY = (PERFECTLY_CORRECT_RUNS / TOTAL_RUNS) * 100

# Cost-Normalized Accuracy (CNA)
CNA = (ACCURACY / AVG_COST_PER_RUN) * 100

# Cost Per Success (CPS)
TOTAL_COST = AVG_COST_PER_RUN * TOTAL_RUNS
CPS = TOTAL_COST / PERFECTLY_CORRECT_RUNS if PERFECTLY_CORRECT_RUNS > 0 else float('inf')

# Pass@8 - Requires 8 consecutive successes
# Note: This requires at least 8 runs. For fewer runs, adjust k accordingly.
k = 8
if TOTAL_RUNS >= k:
    # Check if we have k consecutive perfectly correct runs
    # For simplicity: if we have >= k perfectly correct runs out of total, calculate percentage
    PASS_AT_8 = (PERFECTLY_CORRECT_RUNS / TOTAL_RUNS) * 100 if TOTAL_RUNS >= k else 0
else:
    PASS_AT_8 = 0
    print(f"\n⚠ Warning: Need at least {k} runs to calculate Pass@{k}. Current runs: {TOTAL_RUNS}")

print(f"\n{'='*60}")
print(f"EVALUATION METRICS (Mehta, 2025)")
print(f"{'='*60}")
print(f"Efficacy: {EFFICACY:.2f}%")
print(f"Cost-Normalized Accuracy (CNA): {CNA:.2f}")
print(f"Cost Per Success (CPS): ${CPS:.6f}")
print(f"Pass@8: {PASS_AT_8:.2f}%")
print(f"{'='*60}")