import os
import cv2
import numpy as np
import pickle
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelBinarizer
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Conv2D, MaxPooling2D, Flatten, Dense, Dropout

# 1. Load Data
data = []
labels = []
dataset_path = "dataset"

# Get list of folders (0, 1, +, sq, etc.)
class_list = sorted([d for d in os.listdir(dataset_path) if os.path.isdir(os.path.join(dataset_path, d))])
print(f"Classes Found: {class_list}")

for label in class_list:
    folder_path = os.path.join(dataset_path, label)
    for file in os.listdir(folder_path):
        if file.endswith(".png"):
            img_path = os.path.join(folder_path, file)
            img = cv2.imread(img_path, 0) # Read as grayscale
            img = cv2.resize(img, (28, 28))
            img = np.expand_dims(img, axis=-1) # (28, 28, 1)
            
            data.append(img)
            labels.append(label)

data = np.array(data, dtype="float32") / 255.0
labels = np.array(labels)

# 2. Convert Labels to Numbers (One-Hot Encoding)
lb = LabelBinarizer()
labels = lb.fit_transform(labels)

# Save the label mapping (IMPORTANT)
with open("model_labels.pickle", "wb") as f:
    pickle.dump(lb, f)

# 3. Split Data
(trainX, testX, trainY, testY) = train_test_split(data, labels, test_size=0.2, random_state=42)

# 4. Build CNN Model
model = Sequential()
model.add(Conv2D(32, (3, 3), input_shape=(28, 28, 1), activation='relu'))
model.add(MaxPooling2D(pool_size=(2, 2)))
model.add(Conv2D(64, (3, 3), activation='relu'))
model.add(MaxPooling2D(pool_size=(2, 2)))
model.add(Flatten())
model.add(Dense(128, activation='relu'))
model.add(Dropout(0.5))
model.add(Dense(len(class_list), activation='softmax')) # Output layer

model.compile(loss="categorical_crossentropy", optimizer="adam", metrics=["accuracy"])

# 5. Train
print("Training Model...")
model.fit(trainX, trainY, validation_data=(testX, testY), epochs=20, batch_size=32)

# 6. Save
model.save("my_model.h5")
print("Success! Model saved as 'my_model.h5'")