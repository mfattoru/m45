# Delta 3D Printer Configuration, Calibration, and Geometry Guide

This guide extracts and explains all technical information, visual diagrams, and geometric estimation methods for Delta 3D printers from the provided reference sheets.

---

## 1. The 3 Primary Delta Configuration Values

Diagnosing calibration problems on a Delta 3D printer is much easier once you understand what the three primary configuration values control and how they relate to the physical geometry of the machine.

### Physical Geometry Reference (Top-Right Diagram)
* **Arm Length (Diagonal Rod Length):** Measured diagonally from the center of the top arm joint (at the tower carriage) to the center of the bottom arm joint (at the effector/hotend).
* **Delta Radius:** Measured horizontally from the vertical center axis of the effector (bottom arm joint center) to the vertical line of the tower's top arm joint center when the print head is centered on the bed.
* **Max Z (Z-Height):** Measured vertically from the surface of the print bed directly up to the tip of the nozzle when the print head is centered and homed at its maximum height.

### Parameter Definitions & Functions
* **Max Z:** 
  * **Definition:** Distance from the bed to the nozzle when the head is centered at max height.
  * **Primary Function:** **Controls first layer thickness.**
* **Delta Radius:** 
  * **Definition:** The horizontal distance between top and bottom arm joint centers when the head is centered.
  * **Primary Function:** **Controls the flatness of prints.** 
  * **Symptoms of Error:** Incorrect values cause distorted prints and 1st layer adhesion problems (due to the nozzle dipping into or lifting away from the bed as it moves away from the center).
* **Arm Length:** 
  * **Definition:** The joint center-to-center distance of the arms.
  * **Primary Function:** **Controls the XY scale of prints.** 
  * **Symptoms of Error:** Incorrect values cause prints to be scaled up or down (**equally**) in XY. *(Note: Z scale is independent of Arm Length and is controlled by the `steps/mm` set for each tower).*

---

## 2. Calibration Impact & Troubleshooting

When any of the three primary values are misconfigured, specific, predictable physical symptoms appear during printing:

### Delta Radius Impact (Print Flatness)
Ideally, horizontal moves across the bed remain completely flat and parallel to the print surface (represented by a straight green line).
* **Value Too High $\rightarrow$ Horizontal Moves Concave (Bowl-Shaped):** 
  * As the nozzle moves away from the center toward the outer edges of the bed, it curves **upward** away from the build plate (or dips lower in the center relative to the edges).
* **Value Too Low $\rightarrow$ Horizontal Moves Convex (Dome-Shaped):** 
  * As the nozzle moves away from the center toward the outer edges of the bed, it curves **downward** toward the build plate (or arches higher in the center relative to the edges).

### Arm Length Impact (XY Dimensional Accuracy)
Ideally, a printed object matches the exact intended width/diameter (represented by the green width).
* **Value Too High $\rightarrow$ XY Underscale:** 
  * The printer believes the arms are longer than they actually are, resulting in smaller angular movements and a print that is **narrower/smaller** than intended in the X and Y axes.
* **Value Too Low $\rightarrow$ XY Overscale:** 
  * The printer believes the arms are shorter than they actually are, resulting in larger angular movements and a print that is **wider/larger** than intended in the X and Y axes.

### Max Z Impact (First Layer Height)
Ideally, the nozzle sits just above the bed at the exact layer height to extrude a smooth, properly squished first layer (represented by the flat green line on the bed).
* **Value Too Low $\rightarrow$ 1st Layer High:** 
  * The firmware thinks the bed is closer to the top endstops than it really is. The nozzle stops too high above the bed, causing extruded filament to curl, squiggle, and fail to adhere.
* **Value Too High $\rightarrow$ 1st Layer Thin, or Nozzle Strike:** 
  * The firmware thinks the bed is further away than it really is. The nozzle travels too far down, resulting in an overly squished/thin first layer, or crashing directly into the print bed (**nozzle strike**).

---

## 3. How to Ballpark Delta Arm Length and Build Height from Bed Size

When designing or sizing a Delta 3D printer from scratch, you can geometrically estimate the required arm length and minimum tower height using a right-triangle method based on your desired print bed diameter (width).

### Step-by-Step Geometric Method
1. **Draw Bed Width:** Draw a horizontal baseline representing the full width (diameter) of your print bed ($W_{\text{bed}}$).
2. **Draw Minimum Arm Angle:** From one end of the bed width line, draw a diagonal line upward at your desired minimum arm angle (**$25^\circ\text{--}27^\circ$ recommended**) until it intersects a vertical line rising straight up from the opposite edge of the bed, forming a right triangle. *(This represents the arm reaching all the way across to the far edge of the bed without binding or losing mechanical advantage).*
3. **Determine Arm Length:** The length of this diagonal hypotenuse line is your required **Arm Length** ($L_{\text{arm}}$).
   * *Mathematical equivalent:* $L_{\text{arm}} = \frac{W_{\text{bed}}}{\cos(\theta)}$, where $\theta \approx 25^\circ\text{--}27^\circ$.
4. **Find Minimum Z for Full Bed Reach:** Take that exact **Arm Length** and stand it straight up vertically from the bed level. This vertical height represents the **minimum Z height** required just for the arms to achieve full bed reach (the "dead zone" above the bed needed for the arms and carriages).
5. **Add Desired Z Build Volume:** Add your desired printable **Z build volume** on top of that minimum reach height to determine the **total height** required for the printer's frame/towers (excluding extra space needed for top/bottom frame extrusions, carriages, and hotend assembly).