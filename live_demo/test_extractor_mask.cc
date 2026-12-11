#include <iostream>
#include <vector>
#include <opencv2/opencv.hpp>
#include "ORBextractor.h"

int main()
{
    // Repeatable textured test image.
    cv::Mat image(480, 640, CV_8UC1);
    cv::RNG rng(12345);
    rng.fill(image, cv::RNG::UNIFORM, 0, 256);

    // White = allowed; black = excluded.
    cv::Mat mask(image.size(), CV_8UC1, cv::Scalar(255));
    mask.colRange(0, 320).setTo(0);

    ORB_SLAM3::ORBextractor extractor(
        1200, 1.2f, 8, 20, 7
    );

    std::vector<int> overlap = {-1, -1};
    std::vector<cv::KeyPoint> before, after;
    cv::Mat descriptorsBefore, descriptorsAfter;

    extractor(image, cv::Mat(),
              before, descriptorsBefore, overlap);

    extractor(image, mask,
              after, descriptorsAfter, overlap);

    auto countExcluded = [](const std::vector<cv::KeyPoint>& points)
    {
        int count = 0;
        for (const auto& kp : points)
            if (kp.pt.x < 320) ++count;
        return count;
    };

    int rawExcluded = countExcluded(before);
    int maskedExcluded = countExcluded(after);

    std::cout << "ORB-SLAM3 MASK TEST\n";
    std::cout << "Before: " << before.size() << " keypoints\n";
    std::cout << "After: " << after.size() << " keypoints\n";
    std::cout << "Excluded-region features before: "
              << rawExcluded << "\n";
    std::cout << "Excluded-region features after: "
              << maskedExcluded << "\n";


    for (const auto &kp : after)
    {
        if (kp.pt.x < 320)
        {
            std::cout << "REMAINING KEYPOINT: x="
                      << kp.pt.x
                      << ", y=" << kp.pt.y
                      << ", pyramid_level=" << kp.octave
                      << std::endl;
        }
    }

    bool pass =
        rawExcluded > 0 &&
        maskedExcluded == 0 &&
        !after.empty() &&
        descriptorsAfter.rows == static_cast<int>(after.size());

    std::cout << (pass ? "TEST PASSED" : "TEST FAILED") << "\n";
    return pass ? 0 : 1;
}
