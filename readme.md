# FloorPlanTo3D: The Next Dimension in Architectural Visualization

## Introduction

FloorPlanTo3D introduces an innovative approach to transform 2D floor plan images into customizable 3D models. The process begins with users selecting a floor plan image, which is then sent to a deep learning model for analysis. Subsequently, users have the ability to customize the generated 3D scene according to their preferences.
![2D Floor Plan to 3D Model Conversion - Example a](./images/example1.png) ![2D Floor Plan to 3D Model Conversion - Example b](./images/example2.png) ![2D Floor Plan with Hand Drawn Parts to 3D Model Conversion](./images/handDrawn.png)

FloorPlanTo3D showcases the robust capability to detect and interpret floor plans with different drawing styles, including those with hand-drawn elements.

## Project Components

FloorPlanTo3D is structured into two main parts:

1.  **Mask R-CNN Model Wrapped by REST API**: A sophisticated deep learning model that analyzes and interprets 2D floor plan images.

2.  **Unity Application**: A dynamic application that utilizes the API to construct a 3D scene from the analyzed 2D floor plan images, enabling users to customize their virtual environment.

## New 5-Stage Structural Pipeline Output

The API now returns a rubric-aligned payload under `pipeline` with:

1. `stage_1_floor_plan_parsing`
2. `stage_2_geometry_reconstruction`
3. `stage_3_model_generation`
4. `stage_4_material_tradeoff`
5. `stage_5_explainability`

This includes wall graph reconstruction, room fallback handling, 3D-ready primitives, weighted material ranking, and human-readable justification for each recommendation.

Quick validation commands:

```bash
python test_upload.py
cd FloorPlanTo3D-API
python -m unittest discover -s tests -p "test_*.py"
```

## Installation

This workspace already includes both the Unity client and the API in `FloorPlanTo3D-API/`.

1.  **Create and activate Python environment** (recommended Python 3.6.13 to match TensorFlow 1.15):

```bash
cd FloorPlanTo3D-API
python -m venv .venv
.venv\Scripts\activate
```

2.  **Install API dependencies**:

```bash
pip install -r requirements.txt
```

3.  **Place model weights** at:

```text
FloorPlanTo3D-API/weights/maskrcnn_15_epochs.h5
```

4.  **Run API server**:

```bash
python application.py
```

5.  **Check API health**:

```bash
curl http://localhost:5000/health
```

6.  **Run smoke and pipeline tests**:

```bash
cd ..
python test_upload.py
cd FloorPlanTo3D-API
python -m unittest discover -s tests -p "test_*.py"
```

For Unity usage, open this workspace in Unity Hub/Editor and run the client scene after the API is running locally.

## Customization Features (Our Unity Client)

Users are afforded a wide range of customization options for their 3D models, including but not limited to:

- Snap an image and send to the api to be analyzed
- Modifying the scale to ensure the model matches real-world dimensions.

  <div style="display: flex; align-items: center; justify-content: space-around;">
    <img src="./images/scale2.png" width="500" height="250 alt="Alt text for first image">
    <img src="./images/scale1.png" width="500" height="250 alt="Alt text for second image">
</div>

- Changing the colors and textures of walls.
 <div style="display: flex; align-items: center; justify-content: space-around;">
    <img src="./images/wall1.png" width="500" height="250 alt="Alt text for first image">
    <img src="./images/wall2.png" width="500" height="250 alt="Alt text for second image">
</div>

- Adding furniture and selecting different styles for doors and windows.
<div style="display: flex; align-items: center; justify-content: space-around;">
   <img src="./images/furniture.png" width="500" height="250 alt="Alt text for first image">

</div>

- Have a virtual tour inside the 3D generated floor plan.

## Model Used

FloorPlanTo3D employs the Mask R-CNN model, renowned for its accuracy in object detection and instance segmentation. Our implementation is based on the Matterport version, which is specifically adapted to analyze floor plans effectively. For further details on the Mask R-CNN model, visit the [Mask R-CNN GitHub Repository](https://github.com/matterport/Mask_RCNN).

## Model Training

The model training process involved the following key steps:

- **Data set management**: Utilized a split of 80% training and 20% testing from the Cubicasa5K dataset, which contains 5000 floor plans with diverse drawing styles and is available at [Cubicasa5K Dataset](https://zenodo.org/record/2613548).

- **Model configuration**: Employed Resnet101 as the backbone, with transfer learning from the MS COCO dataset to enhance training efficiency.

- **Training**: Conducted over 15 epochs with a batch size of 1, completed in approximately 40 hours, to detect three classes of objects: walls, windows, and doors.

For an in-depth exploration of the project, refer to the bachelor's thesis available at: [Bachelor Thesis Link](https://drive.google.com/file/d/11xyyv_jUtbEp0WM-ymfffnzX45ryDV0X/view?usp=sharing).

## Author

Fady Aziz Ibrahim

Email: fady.aziz.ibrahim@gmail.com

LinkedIn: [Fady Aziz](https://www.linkedin.com/in/fady-aziz-b40687163/)
