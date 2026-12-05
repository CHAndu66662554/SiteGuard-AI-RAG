# Annotation guide

Annotators label only the narrative, record ID and four required fields: cause, activity, equipment and missing safety control. Use multiple labels only when the narrative states separate mechanisms. Use `unknown` when the narrative does not support a field; do not infer from coded columns.

Cause labels are `fall_from_height`, `fall_same_level`, `struck_by`, `caught_in_or_between`, `electrocution`, `equipment_related`, `excavation_or_collapse`, `fire_or_explosion`, `hazardous_substance`, `other` and `unknown`. Activity and equipment are short normalized phrases. Missing control is the control explicitly absent or contradicted by the narrative; if absent from the report, use `unknown`.

The interface must show no coded fields for the panel test set. The second annotator receives the same narrative and record ID but not the first annotation. Agreement is computed after both exports exist.
