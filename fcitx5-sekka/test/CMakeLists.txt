find_package(GTest REQUIRED)

add_executable(sekka_test
    main.cpp
    basic_test.cpp
)

target_link_libraries(sekka_test
    PRIVATE
        GTest::GTest
        GTest::Main
        PkgConfig::SEKKA
)

target_include_directories(sekka_test
    PRIVATE
        ${CMAKE_SOURCE_DIR}/src
)

include(GoogleTest)
gtest_discover_tests(sekka_test)
