# FloorPlanTo3D Project Workflow and Code Map

This file explains the full project workflow, which code does what, and how material selection works.

## 1) Big Picture Architecture

The project has two main parts:

1. Unity client (frontend + 3D interaction)
2. Python API (detection + structural intelligence pipeline)

Flow at runtime:

1. User uploads/snaps a floor plan in Unity.
2. Unity sends image to API (`POST /`).
3. API runs Mask R-CNN detection.
4. API builds legacy response fields (`points`, `classes`, `averageDoor`, etc.).
5. API runs 5-stage structural pipeline.
6. API returns one JSON with both legacy and pipeline outputs.
7. Unity reads legacy fields and builds walls/doors/windows as 3D objects.
8. User customizes scene (scale, colors, door style, furniture, etc.).

## 2) Which Code Does What

## 2.1 Unity: request, parsing, and scene build

### `Assets/scripts/Analyze.cs`
- Captures image from either camera or loaded texture.
- Encodes PNG and sends multipart form with key `image` to `http://localhost:5000`.
- Stores API response JSON in static `Analyze.data`.
- On success, starts build flow (spawns object with `Builder` component).

### `Assets/scripts/Builder.cs`
- Reads JSON from `Analyze.data` using Unity `JsonUtility` wrappers.
- Extracts:
  - `points` (bbox list)
  - `classes` (wall/window/door class list)
  - `averageDoor` (used for initial scale)
- Sets global scale:
  - `xScale = 1 / averageDoor`
  - `yScale = 1 / averageDoor`
- Instantiates one GameObject per detection:
  - Wall -> `WallMesh`
  - Door -> `Door`
  - Window -> `Window`

### `Assets/scripts/WallMesh.cs`
- Creates wall cube mesh, orientation (horizontal/vertical), position, and scale.
- Adds collider/rigidbody for interactions.
- Generates many tiny helper points tagged `wallPaperr` (`wallpaper_front` and `wallpaper_back`) used by painting selection logic.

### `Assets/scripts/Door.cs` and `Assets/scripts/Window.cs`
- Instantiate prefabs from Resources (`Door`, `windowWall`).
- Compute transform from detected bbox and global scale.
- Add gap-filling logic components (`WindowGaps`) and colliders.

### `Assets/scripts/MenuFunc.cs`
- Handles UI actions:
  - Scale calibration (`ok`, `resetScale`)
  - Camera mode switching
  - Enter/exit customization mode
  - Painter mode and furniture controls
- Recomputes geometry transforms after scale change for walls/doors/windows/fillers.

## 2.2 Unity: customization and "material" behavior

There are two different meanings of "material" in this project:

1. Structural building materials (RCC, Brick, Steel...) from API recommendations.
2. Visual appearance materials/colors in Unity scene customization.

### Visual color/painting selection

#### `Assets/scripts/CanCustomize.cs`
- Raycasts from player click to choose what is being customized:
  - wall
  - door prefab instance
  - window prefab instance

#### `Assets/scripts/global_selection.cs`
- Handles drag selection region in painter mode.
- Collects touched wallpaper helper colliders.

#### `Assets/scripts/selected_dictionary.cs`
- Groups selected wallpaper points by wall.
- Sorts points and creates temporary connecting paint strips (primitive cubes).
- Applies live color from `FlexibleColorPicker` to provisional strips:
  - `go.GetComponent<MeshRenderer>().material.color = picker.color`

This is where color/material-like visual painting is actually applied.

### Door model/style selection

#### `Assets/scripts/Inventory.cs`
- Door buttons call `ChangeDoor(...)`.
- `ChangeDoor(...)` calls `Door.changeDoorShape(name)`.

#### `Assets/scripts/Door.cs`
- `changeDoorShape(name)` destroys old door child and loads a new prefab from `Resources.Load(name)`.

This changes door mesh/style, not structural material ranking.

## 2.3 Python API: request handling and pipeline orchestration

### `FloorPlanTo3D-API/application.py`
- Flask app with:
  - `GET /health`
  - `GET|POST /`
- Validates image extension/decoding.
- Lazy-loads Mask R-CNN model + weights.
- Runs inference and creates detection list (`bbox`, class, score).
- Returns:
  - Legacy Unity fields (`points`, `classes`, `Width`, `Height`, `averageDoor`)
  - `pipeline` field from `run_structural_pipeline(...)`

### `FloorPlanTo3D-API/structural_pipeline.py`
- Converts detections into stage-ready arrays.
- Computes pixel-to-meter using detected average door width.
- Calls all stages in order:
  1. parse_floor_plan
  2. reconstruct_geometry
  3. generate_3d_model
  4. recommend_materials
  5. build_explainability
- Assembles final stage payloads and summaries.

## 3) 5-Stage Structural Pipeline Code Map

### Stage 1 - Floor Plan Parsing
- File: `FloorPlanTo3D-API/pipeline/stage_1_floor_plan_parsing.py`
- Main job:
  - Convert wall ROIs -> snapped line segments
  - Convert door/window ROIs -> opening objects
  - Merge collinear walls
  - Estimate room boxes from wall enclosure
- Fallback behavior:
  - If no walls are detected, create a synthetic rectangle and mark fallback.

### Stage 2 - Geometry Reconstruction
- File: `FloorPlanTo3D-API/pipeline/stage_2_geometry_reconstruction.py`
- Main job:
  - Build wall graph (`nodes`, `edges`)
  - Add synthetic enclosure edges if boundaries are incomplete
  - Classify walls with span + boundary checks:
    - `partition_wall`
    - `load_bearing_wall`
    - `long_span` (>5m)
  - Associate openings to nearest wall edge

### Stage 3 - Model Generation
- File: `FloorPlanTo3D-API/pipeline/stage_3_model_generation.py`
- Delegates to `build_3d_model(...)` in `pipeline/shared.py`.
- Produces 3D-ready primitives:
  - wall start/end points in meters
  - height/thickness
  - slab metadata
  - openings list

### Stage 4 - Material Tradeoff (Core material selection logic)
- File: `FloorPlanTo3D-API/pipeline/stage_4_material_tradeoff.py`
- Material DB + base weights come from `pipeline/shared.py`.

Base formula:

`score = w_cost*cost + w_strength*strength + w_durability*durability`

But final ranking uses more than base score:

1. Dynamic weights by demand (`low`/`medium`/`high`) from span.
2. Suitability bonus if element type is in material `best_use`.
3. Context adjustment (example: long spans favor Steel/RCC).
4. Diversity adjustment to avoid overusing same material repeatedly.

For each element, the API returns top recommendations with:
- component scores
- weighted contributions
- dynamic weights used
- adjustments applied
- plain-language tradeoff explanation

### Stage 5 - Explainability
- File: `FloorPlanTo3D-API/pipeline/stage_5_explainability.py`
- Builds decision trace per stage.
- Creates reason text for top material choices.
- Summarizes structural concerns (especially long spans).

## 4) How Material Is Being Selected Exactly

## 4.1 Structural material recommendation (API)

Selection is done in `recommend_materials(...)`:

1. Iterate structural elements from geometry analysis:
   - load-bearing walls
   - partition walls
   - slab
   - long-span group (if any)
2. For each material candidate:
   - map qualitative labels (Low/High/Very High...) to numeric component scores
   - compute weighted score using element-specific and demand-adjusted weights
   - apply suitability/context/diversity adjustments
3. Sort by adjusted score descending.
4. Keep top-k (default 3).
5. Return top recommendation + justification and alternatives.

So the recommendation is algorithmic and deterministic from geometry + weight rules.

## 4.2 Visual material/color in Unity

Unity currently does not auto-apply API material recommendation (e.g., "RCC") to wall shaders/meshes.

What Unity currently applies:
- Manual color painting through `selected_dictionary.cs` and color picker.
- Door prefab style switching through `Inventory.cs` + `Door.changeDoorShape(...)`.

That means:
- API material recommendation = structural guidance in JSON.
- Unity visual customization = user-controlled appearance tools.

## 5) Important Integration Note

Right now, the API pipeline output is rich, but Unity build logic still consumes legacy fields (`points`, `classes`, `averageDoor`).

So there are effectively two tracks:

1. Legacy track powers current Unity geometry creation.
2. New `pipeline` track provides structural intelligence, recommendations, and explainability.

A future integration step would be to make Unity read `pipeline.stage_4_material_tradeoff` and map recommended materials to actual Unity material assets/prefabs.

## 6) Quick Debug Checklist (If Something Looks Wrong)

1. Check API health first: `GET /health`.
2. Verify response JSON contains both legacy fields and `pipeline`.
3. If Unity geometry scale is off, inspect `averageDoor` and `Builder.xScale/yScale`.
4. If painting selection fails, confirm wallpaper helper points are generated by `WallMesh.addWallPaperPoints(...)`.
5. If door style change fails, verify prefab names in `Resources` match Inventory button mappings.

## 7) One-Line Summary

The system detects floor plan objects, builds structural understanding through a 5-stage API pipeline (including algorithmic material recommendations), while Unity currently renders geometry via legacy fields and lets users manually control visual materials/colors and object styles.
