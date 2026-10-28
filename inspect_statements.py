import os

def peek_csv(filename: str, num_lines: int = 15):
    print(f"\n{'='*20} {filename} {'='*20}")
    if not os.path.exists(filename):
        print(f"File '{filename}' not found! Check the file name.")
        return
        
    try:
        with open(filename, "r", encoding="utf-8", errors="replace") as f:
            for i in range(num_lines):
                line = f.readline()
                if not line:
                    break
                print(f"Line {i+1:02d}: {line.strip()}")
    except Exception as e:
        print(f"Error reading {filename}: {e}")

if __name__ == "__main__":
    peek_csv("sbi_statement.csv")
    peek_csv("iob_statement.csv")