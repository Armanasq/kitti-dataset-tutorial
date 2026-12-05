# KITTI dataset tutorial

A practical notebook for exploring the KITTI autonomous-driving data. The original notebook is retained at [KITTI-Dataset.ipynb](KITTI-Dataset.ipynb); its saved outputs include dataset visualizations. Download the file for local use if the GitHub notebook renderer cannot display it.

## Choose the correct dataset

| KITTI collection | Contents and intended use |
|---|---|
| [Raw data](https://www.cvlibs.net/datasets/kitti/raw_data.php) | Drive recordings, camera images, Velodyne sweeps, OXTS navigation measurements, calibration and timestamps |
| [Odometry benchmark](https://www.cvlibs.net/datasets/kitti/eval_odometry.php) | Numbered stereo sequences and trajectory evaluation; reference poses are available for sequences 00–10 |
| [Object detection](https://www.cvlibs.net/datasets/kitti/eval_object.php) | Detection annotations and benchmark-specific calibration |

For multi-sensor work, start with synchronized and rectified raw recordings. The unsynchronized streams cannot be matched simply by file index. Download calibration for the corresponding recording date, not just the image or LiDAR archive.

A typical synchronized raw drive contains image_00 through image_03, velodyne_points and oxts directories, each with data and timestamp files. Keep the date-specific calibration text files alongside the drives.

## Recording preflight

Before opening the notebook, inspect a complete synchronized raw drive using the standard-library utility [inspect_drive.py](inspect_drive.py). Python 3.10 or later; no additional packages required.

```bash
python inspect_drive.py /path/to/2011_09_26/2011_09_26_drive_0005_sync
```

The report covers the four cameras, Velodyne and OXTS streams. It checks matching frame indices, nanosecond timestamp ordering, basic record formats and required rectified-camera and extrinsic calibration fields. Median sensor periods and timestamp offsets relative to image_02 are reported in milliseconds. Use `--calibration-dir` if the date-specific calibration is stored separately.

This is a structural and timing inspection, not a sensor-calibration verification or a full image/point-cloud decoder. It rejects incomplete recordings; use the notebook for other KITTI collections. Run `python -m unittest discover -s tests -v` to test the utility against small synthetic recordings.

## Local setup

```sh
git clone https://github.com/Armanasq/kitti-dataset-tutorial.git
cd kitti-dataset-tutorial
python -m venv .venv
source .venv/bin/activate
python -m pip install jupyter numpy matplotlib opencv-python pykitti plotly progressbar2
jupyter notebook KITTI-Dataset.ipynb
```

This is a suggested exploratory environment, not a reconstruction of the original notebook's exact dependencies. Replace notebook paths with your downloaded dataset location and inspect cells before running them. The 2023 notebook has not been rerun in a clean environment.

## Checks before using data in a navigation pipeline

- Keep sensor timestamps and frame identifiers with each measurement; do not assume camera and IMU rates match.
- A Velodyne binary scan stores four float32 values per point (x, y, z, reflectance). Preserve the distinction between reflectance and a homogeneous-coordinate component.
- Apply the correct camera rectification and extrinsic transforms before projecting points. Reject points behind the camera.
- Treat OXTS reference poses and odometry benchmark poses as different products. Record the coordinate frame and alignment protocol when evaluating trajectories.
- Separate whole drives or sequences for independent validation, rather than randomly splitting adjacent frames.

## References and use

Geiger, Lenz and Urtasun, *Are we ready for autonomous driving? The KITTI vision benchmark suite*, CVPR 2012. See the [official benchmark](https://www.cvlibs.net/datasets/kitti/) for task-specific citation requirements and data terms. Dataset files are not distributed as a separate download in this repository; embedded notebook outputs are historical examples. No standalone code licence is currently provided.

## Author and maintainer

**Arman Asgharpoor Golroudbari**

[ORCID](https://orcid.org/0000-0001-6271-4533) · [Google Scholar](https://scholar.google.com/citations?user=IlAgF9UAAAAJ) · [Academic website](https://armanasq.github.io/) · [GitHub](https://github.com/Armanasq) · [Academic email](mailto:A.Asgharpoor@ut.ac.ir)

## Citation

Cite the tutorial or recording inspector if you reuse its material or implementation. Cite the original KITTI benchmark independently, following the official dataset's citation requirements. Machine-readable citation metadata: [CITATION.cff](CITATION.cff).

```bibtex
@software{asgharpoor2026kittitutorial,
  author = {Asgharpoor Golroudbari, Arman},
  title = {{KITTI Dataset Tutorial and Synchronized Raw Recording Inspector}},
  year = {2026},
  url = {https://github.com/Armanasq/kitti-dataset-tutorial},
  note = {Computer software; specify the revision used}
}
```
