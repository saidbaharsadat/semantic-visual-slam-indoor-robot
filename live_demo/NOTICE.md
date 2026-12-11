# Live demonstration source and licensing

The C++ integration is based on ORB-SLAM3 by UZ-SLAMLab at commit
`4452a3c4ab75b1cde34e5505a36ec3f9edcdc4c4`.

`patches/orbslam3-person-mask.patch` contains modifications and context from
ORB-SLAM3. Those files retain ORB-SLAM3's GPL-3.0-or-later license and their
upstream copyright notices. A copy of the upstream license is included at
[patches/LICENSE.ORB_SLAM3](patches/LICENSE.ORB_SLAM3). The main repository's
MIT license does not replace the license of this patch or the patched ORB-SLAM3
source.

The standalone launcher, receiver, configuration and extractor test were
developed for this project. The receiver links to ORB-SLAM3, so distribution of
the combined executable must follow the applicable ORB-SLAM3 license.
Third-party dependencies retain their own licenses as described in the
upstream ORB-SLAM3 `Dependencies.md`.

The patch was generated from the original upstream archive and the local
person-mask development source. Packaging changes add deterministic build
targets and configurable recording directories. The Python launcher additionally
uses a configurable camera URL, unique session directories and complete pipe
writes.

Upstream source and license are available at
[UZ-SLAMLab/ORB_SLAM3](https://github.com/UZ-SLAMLab/ORB_SLAM3/tree/4452a3c4ab75b1cde34e5505a36ec3f9edcdc4c4).
