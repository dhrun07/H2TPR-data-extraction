import torch
import psutil

print("=== RAM ===")
ram = psutil.virtual_memory()
print(f"Total: {ram.total / (1024**3):.2f} GB")
print(f"Available: {ram.available / (1024**3):.2f} GB")

print("\n=== CUDA ===")
print("CUDA Available:", torch.cuda.is_available())
if torch.cuda.is_available():
    print("Device Count:", torch.cuda.device_count())
    print("Device Name:", torch.cuda.get_device_name(0))
    print("CUDA version:", torch.version.cuda)
    try:
        # Check memory
        t = torch.cuda.get_device_properties(0).total_memory
        r = torch.cuda.memory_reserved(0)
        a = torch.cuda.memory_allocated(0)
        f = t - a  # simple approximation
        print(f"Total VRAM: {t / (1024**3):.2f} GB")
    except Exception as e:
        print("Error getting VRAM:", e)
else:
    print("No CUDA GPU detected. Running on CPU.")
