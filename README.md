# Enhanced Archery System for Visually Impaired Athletes

An assistive engineering prototype developed to support inclusive archery through computer vision, auditory feedback, and accessible physical design.

**ENGN 2220 – Engineering Projects II | Winter 2025**  
University of Prince Edward Island, Cairo Campus

## Project overview

The team designed and prototyped a system to help visually impaired athletes participate in archery training with greater independence. The prototype combines a camera-based detection system, real-time audio feedback, and mechanical components for repeatable positioning.

## System components

- **Computer vision:** Python and OpenCV for detecting and interpreting features of the target.
- **Auditory feedback:** eSpeak for verbal feedback rather than relying on visual displays.
- **Embedded processing:** Raspberry Pi and Picamera2.
- **Mechanical design:** SolidWorks-designed camera mount, laser mount and magnetic foot locator.

## Repository structure

| Directory | Contents |
|---|---|
| `src/` | Original final Python implementation |
| `milestones/` | Intermediate Python development milestones |
| `cad/` | Original CAD drawing PDFs |
| `docs/` | Final report, literature review, results, manual, poster, brochure and presentation |
| `media/` | Expo video and speech demonstration |
| `assets/` | Original target artwork |

## Software environment

The original implementation was developed for Raspberry Pi with a compatible camera and a graphical display. Its dependencies include Python 3, OpenCV, NumPy, Picamera2 and the eSpeak command-line utility. The repository preserves the original implementation; hardware-dependent behavior has not been independently retested.

## Documentation

- [Final technical report](docs/Projects_II_Final_Report.pdf)
- [Project poster](docs/Archery%20Poster.pdf)
- [Results and analysis](docs/Results%20%26%20Analysis.pdf)
- [Expo demonstration](media/ExpoVideo.mp4)

## Team

Nourhan Abdelaziz, Malak Khalil, Farah Abdelaziz, and Ahmed Abdelkhalek.

## Project status

Academic prototype completed in Winter 2025. Further validation, including broader participant trials and robustness testing, was identified as future work.

## Sharing and attribution

This is a collaborative academic project. Obtain the team's permission before releasing project materials publicly; the original report includes institutional contact details. No open-source license has been assigned.
