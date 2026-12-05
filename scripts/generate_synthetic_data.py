from rootlens.dataset.generator import SyntheticDatasetGenerator

if __name__ == "__main__":
    SyntheticDatasetGenerator().write_dataset("datasets/synthetic")
    print("Generated synthetic datasets in datasets/synthetic")
