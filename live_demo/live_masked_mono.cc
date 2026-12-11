#include <iostream>
#include <string>
#include <cstdint>
#include <cstdlib>
#include <opencv2/opencv.hpp>
#include "System.h"

// PERSON_MASK_LIVE_RUNNER_V1
// Input packet:
// double timestamp, int32 width, int32 height,
// width*height*3 BGR bytes, width*height mask bytes.
// Mask: 0 = exclude, 255 = allow.

int main(int argc, char **argv)
{
    if (argc != 3)
    {
        std::cerr
            << "Usage: live_masked_mono vocabulary settings\n";
        return 1;
    }

    try
    {
        ORB_SLAM3::System SLAM(
            argv[1],
            argv[2],
            ORB_SLAM3::System::MONOCULAR,
            true
        );

        std::cerr << "SLAM INITIALIZED\n";
        std::cerr << "Waiting for YOLO frames...\n";

        int frameCount = 0;

        while (true)
        {
            double timestamp;
            int32_t width, height;

            if (!std::cin.read(
                reinterpret_cast<char*>(&timestamp),
                sizeof(timestamp)))
                break;

            if (!std::cin.read(
                reinterpret_cast<char*>(&width),
                sizeof(width)))
                break;

            if (!std::cin.read(
                reinterpret_cast<char*>(&height),
                sizeof(height)))
                break;

            if (width <= 0 || height <= 0 ||
                width > 1920 || height > 1080)
            {
                std::cerr << "Invalid frame dimensions\n";
                break;
            }

            cv::Mat image(height, width, CV_8UC3);
            cv::Mat allowedMask(height, width, CV_8UC1);

            if (!std::cin.read(
                reinterpret_cast<char*>(image.data),
                image.total() * image.elemSize()))
                break;

            if (!std::cin.read(
                reinterpret_cast<char*>(allowedMask.data),
                allowedMask.total()))
                break;

            // The fifth argument is our C++ mask extension.
            SLAM.TrackMonocular(
                image,
                timestamp,
                {},
                "",
                allowedMask
            );

            frameCount++;

            int excluded =
                static_cast<int>(
                    allowedMask.total()
                ) - cv::countNonZero(allowedMask);

            if (frameCount % 10 == 0)
            {
                std::cerr
                    << "[SLAM] Frames: " << frameCount
                    << " | Excluded pixels: " << excluded
                    << std::endl;
            }
        }

        SLAM.Shutdown();

        const char* configuredOutput = std::getenv("SLAM_OUTPUT_DIR");
        const std::string outputDirectory = configuredOutput
            ? configuredOutput : "person_mask_tests";
        SLAM.SaveKeyFrameTrajectoryTUM(
            outputDirectory + "/live_keyframes_tum.txt"
        );

        std::cerr
            << "SLAM FINISHED. Frames: "
            << frameCount << std::endl;

        return 0;
    }
    catch (const std::exception &e)
    {
        std::cerr
            << "SLAM ERROR: "
            << e.what() << std::endl;
        return 1;
    }
}
