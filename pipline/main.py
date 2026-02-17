"""Main pipeline - runs extraction and evaluation in one go"""
from pipline.extract import process_emails
from pipline.evaluate import evaluate


def main():
    """Run complete pipeline: extraction + evaluation"""
    # Step 1: Extract data from emails
    print("STEP 1: Extracting data from emails...")
    try:
        process_emails()
        print("✅ Extraction completed successfully!")
    except Exception as e:
        print(f"❌ Extraction failed: {e}")
        return

    # Step 2: Evaluate accuracy
    print("STEP 2: Evaluating accuracy...")
    try:
        evaluate()
        print("✅ Evaluation completed successfully!")
    except Exception as e:
        print(f"❌ Evaluation failed: {e}")
        return
    
    print("✅ PIPELINE COMPLETED SUCCESSFULLY!")


if __name__ == "__main__":
    main()
