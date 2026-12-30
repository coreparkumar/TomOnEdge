import os

project_root = r'D:\GitHub\TomOnEdge'
trip_path = os.path.join(project_root, 'trips', 'pune-hinjewadi-to-kothrud')

# Remove STAGE.md from all Pune trip stages, keeping CONTEXT.md
removed = 0
for stage in sorted(os.listdir(trip_path)):
    stage_path = os.path.join(trip_path, stage)
    if not os.path.isdir(stage_path):
        continue
    
    stage_md = os.path.join(stage_path, 'STAGE.md')
    context_md = os.path.join(stage_path, 'CONTEXT.md')
    
    if os.path.exists(stage_md) and os.path.exists(context_md):
        os.remove(stage_md)
        removed += 1
        print(f"Removed: {stage_md}")

print(f"\nSTAGE.md cleanup complete for Pune trip. Removed {removed} files.")
