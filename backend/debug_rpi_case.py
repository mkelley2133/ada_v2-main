import bpy
import os
import math

# Clear scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Raspberry Pi 5 dimensions (mm)
pi_length = 85.0
pi_width = 56.0
pi_height = 17.0
wall_thickness = 2.0
margin = 2.0

# Create outer box
outer_length = pi_length + (2 * margin) + (2 * wall_thickness)
outer_width = pi_width + (2 * margin) + (2 * wall_thickness)
outer_height = pi_height + (2 * wall_thickness) + 5.0  # Extra height for components

bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
outer_box = bpy.context.active_object
outer_box.scale = (outer_length/2, outer_width/2, outer_height/2)

# Create inner cavity (subtract from outer box)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, wall_thickness))
inner_cavity = bpy.context.active_object
inner_cavity.scale = ((pi_length + 2*margin)/2, (pi_width + 2*margin)/2, (pi_height + 2*wall_thickness)/2)

# Boolean difference to create hollow case
outer_box.select_set(True)
bpy.context.view_layer.objects.active = outer_box
inner_cavity.select_set(True)
bpy.ops.bool.object.boolean_operation()
bpy.ops.object.delete(use_global=False)

# Add mounting holes
hole_positions = [
    (pi_length/2 - 3.5, pi_width/2 - 3.5, -outer_height/2 + wall_thickness),
    (-pi_length/2 + 3.5, pi_width/2 - 3.5, -outer_height/2 + wall_thickness),
    (pi_length/2 - 3.5, -pi_width/2 + 3.5, -outer_height/2 + wall_thickness),
    (-pi_length/2 + 3.5, -pi_width/2 + 3.5, -outer_height/2 + wall_thickness)
]

for pos in hole_positions:
    bpy.ops.mesh.primitive_cylinder_add(radius=1.5, depth=outer_height, location=pos)
    hole = bpy.context.active_object
    outer_box.select_set(True)
    bpy.context.view_layer.objects.active = outer_box
    hole.select_set(True)
    bpy.ops.bool.object.boolean_operation()
    bpy.ops.object.delete(use_global=False)

# Add ventilation slots on top
for i in range(5):
    x_pos = -outer_width/4 + i * (outer_width/10)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, x_pos, outer_height/2 - 1))
    vent = bpy.context.active_object
    vent.scale = (outer_length/3, 2, 1)
    outer_box.select_set(True)
    bpy.context.view_layer.objects.active = outer_box
    vent.select_set(True)
    bpy.ops.bool.object.boolean_operation()
    bpy.ops.object.delete(use_global=False)

# Add USB-C cutout on side
bpy.ops.mesh.primitive_cube_add(size=1, location=(outer_length/2, 0, -outer_height/4))
usb_cutout = bpy.context.active_object
usb_cutout.scale = (wall_thickness, 15, 5)
outer_box.select_set(True)
bpy.context.view_layer.objects.active = outer_box
usb_cutout.select_set(True)
bpy.ops.bool.object.boolean_operation()
bpy.ops.object.delete(use_global=False)

# Select the final case
bpy.ops.object.select_all(action='DESELECT')
outer_box.select_set(True)

# Export to STL
output_path = os.path.join(os.getcwd(), "output.stl")
bpy.ops.export_mesh.stl(filepath=output_path, use_selection=True)

print(f"Raspberry Pi 5 case STL exported to: {output_path}")
