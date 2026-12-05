from pathlib import Path
from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]
SLIDES = ["Project title", "Problem and context", "Dataset and limitations", "Objectives", "Architecture", "Annotation schema", "Traditional baseline", "Open-weight extraction", "Evaluation status", "Safety analytics", "Hybrid retrieval", "Warning demo", "Retrieval evaluation", "Indian adaptation", "Limitations and conclusion"]

def main() -> None:
    presentation = Presentation()
    for title in SLIDES:
        slide = presentation.slides.add_slide(presentation.slide_layouts[1])
        slide.shapes.title.text = title
        slide.placeholders[1].text = "Actual metrics and screenshots are inserted only when verified artifacts are available."
    out = ROOT / "submission/siteguard_ai_case_study.pptx"
    out.parent.mkdir(parents=True, exist_ok=True)
    presentation.save(out)
    print(out)

if __name__ == "__main__":
    main()
