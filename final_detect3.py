# Delay is added to prevent rapid counting of the same object. The user can adjust the detection delay by changing the DETECTION_DELAY variable. The detected objects are saved to a CSV file when the user exits the application.

import cv2
import csv
import threading
import time
import tkinter as tk
from tkinter import messagebox, Scrollbar, Frame
from ultralytics import YOLO
from PIL import Image, ImageTk

# Load the trained YOLO model
# model_path = r"D:\AIT YOLO\my_model\my_model.pt"
model_path = r"my_model\my_model.pt"
model = YOLO(model_path)

# Define class names and prices
class_names = {"Glass": 50, "Room Freshener": 150, "Sanitizer": 100, "Spoon": 20}

# File path for structured data storage
csv_file = "detected_objects.csv"

# Dictionary to store detected items and their quantities
detected_items = {}

# Dictionary to store last detected time for each object
last_detected_time = {}

# Detection delay in seconds
DETECTION_DELAY = 2  

# Flag for stopping detection when the user exits
detecting = True

def update_total_price():
    """Update total price based on detected items and their quantities."""
    total_price = sum(int(detected_items[item].get()) * class_names[item] for item in detected_items)
    total_price_label.config(text=f"Total Price: ₹ {total_price}")

# Function to update the camera feed inside Tkinter
def update_camera():
    global detecting
    while detecting:
        ret, frame = cap.read()
        if not ret:
            break

        # Define detection area
        h, w, _ = frame.shape
        startX, startY = w // 6, h // 6
        endX, endY = 5 * w // 6, 5 * h // 6
        cv2.rectangle(frame, (startX, startY), (endX, endY), (255, 0, 0), 2)

        # Crop to detection area
        cropped_frame = frame[startY:endY, startX:endX]

        # Run YOLO model
        results = model(cropped_frame)

        for result in results:
            for box in result.boxes:
                confidence = box.conf.item()
                if confidence > 0.5:
                    class_id = int(box.cls.item())
                    detected_object = list(class_names.keys())[class_id]

                    # Check the last detection time to prevent rapid counting
                    current_time = time.time()
                    if detected_object in last_detected_time and (current_time - last_detected_time[detected_object] < DETECTION_DELAY):
                        continue  # Skip if detected within the delay time

                    last_detected_time[detected_object] = current_time  # Update last detection time

                    if detected_object not in detected_items:
                        detected_items[detected_object] = tk.StringVar(value="1")
                        add_item_to_gui(detected_object)
                    else:
                        # If already detected, increase quantity
                        current_quantity = int(detected_items[detected_object].get())
                        detected_items[detected_object].set(str(current_quantity + 1))

                    # Draw bounding box on detected object
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    x1 += startX
                    y1 += startY
                    x2 += startX
                    y2 += startY
                    label = f"{detected_object}: {confidence:.2f}"
                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    cv2.putText(frame, label, (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

        # Convert OpenCV image to PIL format for Tkinter
        img = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img = Image.fromarray(img)
        img = ImageTk.PhotoImage(image=img)

        # Update Tkinter label with new image
        camera_label.config(image=img)
        camera_label.image = img

# Function to add detected item to GUI
def add_item_to_gui(item_name):
    row = len(item_widgets)
    label = tk.Label(item_frame, text=item_name, font=("Arial", 12))
    price_label = tk.Label(item_frame, text=f"Price: ₹ {class_names[item_name]} ", font=("Arial", 10))
    entry = tk.Entry(item_frame, textvariable=detected_items[item_name], width=5)
    delete_button = tk.Button(item_frame, text="Delete", command=lambda: delete_item(item_name))

    label.grid(row=row, column=0, padx=5, pady=5)
    price_label.grid(row=row, column=1, padx=5, pady=5)
    entry.grid(row=row, column=2, padx=5, pady=5)
    delete_button.grid(row=row, column=3, padx=5, pady=5)

    detected_items[item_name].trace_add("write", lambda *args: update_total_price())
    item_widgets[item_name] = (label, price_label, entry, delete_button)
    update_total_price()

# Function to delete an item from the GUI and dictionary
def delete_item(item_name):
    if item_name in item_widgets:
        for widget in item_widgets[item_name]:
            widget.destroy()
        del item_widgets[item_name]
        del detected_items[item_name]
        update_total_price()

# Function to save detected items and quantities to CSV
def save_to_csv():
    with open(csv_file, mode="w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["Item", "Quantity", "Price"])  # CSV Header
        for item, qty_var in detected_items.items():
            writer.writerow([item, qty_var.get(), class_names[item]])

    messagebox.showinfo("Success", "All items saved to CSV!")
    close_application()

# Function to close the application
def close_application():
    global detecting
    detecting = False
    cap.release()
    cv2.destroyAllWindows()
    root.quit()

# Open webcam
cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("Error: Cannot open webcam")
    exit()

# Create main Tkinter window
root = tk.Tk()
root.title("Object Detection and Quantity Entry")

# Camera feed label
camera_label = tk.Label(root)
camera_label.pack()

# Scrollable frame for detected items
scroll_frame = Frame(root)
scroll_frame.pack(fill=tk.BOTH, expand=True)
canvas = tk.Canvas(scroll_frame, height=150)
item_frame = tk.Frame(canvas)
scrollbar = Scrollbar(scroll_frame, orient="vertical", command=canvas.yview)
canvas.configure(yscrollcommand=scrollbar.set)
scrollbar.pack(side="right", fill="y")
canvas.pack(side="left", fill="both", expand=True)
canvas.create_window((0, 0), window=item_frame, anchor="nw")

def on_frame_configure(event):
    canvas.configure(scrollregion=canvas.bbox("all"))

item_frame.bind("<Configure>", on_frame_configure)

# Dictionary to store GUI widgets for each detected item
item_widgets = {}

# Total Price Label
total_price_label = tk.Label(root, text="Total Price: ₹ 0 ", font=("Arial", 14, "bold"))
total_price_label.pack()

# Buttons for user actions
button_frame = tk.Frame(root)
button_frame.pack()
save_button = tk.Button(button_frame, text="Save & Exit", command=save_to_csv)
save_button.pack(pady=10)

# Start camera thread
camera_thread = threading.Thread(target=update_camera, daemon=True)
camera_thread.start()

# Run Tkinter main loop
root.mainloop()




