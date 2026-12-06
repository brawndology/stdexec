import os

from conan import ConanFile
from conan.tools.build.cppstd import check_min_cppstd
from conan.tools.cmake import CMake, cmake_layout
from conan.tools.files import copy
from conan.tools.scm import Git

from conan.tools.build import build_jobs


class StdexecPackage(ConanFile):
    name = "p2300"
    description = "std::execution"
    author = "Michał Dominiak, Lewis Baker, Lee Howes, Kirk Shoop, Michael Garland, Eric Niebler, Bryce Adelstein Lelbach"
    topics = ("WG21", "concurrency")
    homepage = "https://github.com/NVIDIA/stdexec"
    url = "https://github.com/NVIDIA/stdexec"
    license = "Apache 2.0"

    settings = "os", "arch", "compiler", "build_type"
    options = {
        # Legacy name for backward compatibility. Use parallel_scheduler instead.
        "system_context": [True, False],
        "parallel_scheduler": [True, False],
        "build_modules": [True, False],
    }
    default_options = {
        "system_context": False,
        "parallel_scheduler": False,
        "build_modules": True,
    }
    exports_sources = (
        "modules/*",
        "include/*",
        "src/*",
        "test/*",
        "examples/*",
        "cmake/*",
        "CMakeLists.txt",
    )
    generators = "CMakeToolchain"

    def configure(self):
        if self.options.system_context:
            self.options.parallel_scheduler = True
        if self.options.parallel_scheduler or self.options.build_modules:
            self.package_type = "static-library"
        else:
            self.package_type = "header-library"

    def validate(self):
        check_min_cppstd(self, "20")

    def set_version(self):
        if not self.version:
            git = Git(self, self.recipe_folder)
            self.version = git.get_commit()

    def layout(self):
        cmake_layout(self)
        if self.options.parallel_scheduler:
            self.cpp.build.components["parallel_scheduler"].libdirs = (
                self.cpp.build.libdirs
            )

    def build(self):
        skip_test = self.conf.get("tools.build:skip_test", default=False)
        parallel_scheduler = "ON" if self.options.parallel_scheduler else "OFF"
        build_modules = "ON" if self.options.build_modules else "OFF"

        if not skip_test and self.options.build_modules:
            test_build_dir = os.path.join(self.build_folder, "test-headers")
            os.makedirs(test_build_dir, exist_ok=True)
            toolchain = os.path.join(self.generators_folder, "conan_toolchain.cmake")
            generator = self.conf.get("tools.cmake.cmaketoolchain:generator")
            gen_flag = f'-G "{generator}"' if generator else ""
            jobs = build_jobs(self)

            self.run(
                f'cmake {gen_flag} -DCMAKE_TOOLCHAIN_FILE="{toolchain}" '
                f'-DCMAKE_POLICY_DEFAULT_CMP0091="NEW" '
                f'-DCMAKE_BUILD_TYPE="{self.settings.build_type}" '
                f'-DSTDEXEC_BUILD_TESTS="ON" -DSTDEXEC_BUILD_EXAMPLES="ON" '
                f'-DSTDEXEC_BUILD_PARALLEL_SCHEDULER="{parallel_scheduler}" '
                f'-DSTDEXEC_BUILD_MODULES="OFF" "{self.source_folder}"',
                cwd=test_build_dir,
            )
            self.run(f'cmake --build "{test_build_dir}" -j{jobs}')
            self.run(f'ctest --test-dir "{test_build_dir}" --output-on-failure -j{jobs}')

        main_tests = "OFF" if (skip_test or self.options.build_modules) else "ON"
        cmake = CMake(self)
        cmake.configure(
            variables={
                "STDEXEC_BUILD_TESTS": main_tests,
                "STDEXEC_BUILD_EXAMPLES": main_tests,
                "STDEXEC_BUILD_PARALLEL_SCHEDULER": parallel_scheduler,
                "STDEXEC_BUILD_MODULES": build_modules,
            }
        )
        cmake.build()
        if main_tests == "ON":
            cmake.test()

    def package_id(self):
        if not self.info.options.parallel_scheduler and not self.info.options.build_modules:
            # Clear settings because this package is header-only.
            self.info.clear()

    def package(self):
        cmake = CMake(self)
        cmake.install()

        if self.options.build_modules:
            copy(
                self,
                "p2300-modules.cmake",
                src=os.path.join(self.source_folder, "cmake"),
                dst=os.path.join(self.package_folder, "lib", "cmake"),
            )

    def package_info(self):
        self.cpp_info.set_property("cmake_file_name", "P2300")
        self.cpp_info.set_property("cmake_target_name", "P2300::P2300")
        self.cpp_info.set_property("cmake_target_aliases", ["STDEXEC::stdexec"])

        if self.options.build_modules:
            self.cpp_info.set_property("cmake_build_modules", ["lib/cmake/p2300-modules.cmake"])

        if self.options.parallel_scheduler:
            self.cpp_info.components["stdexec"].set_property("cmake_target_name", "P2300::P2300")
            self.cpp_info.components["stdexec"].set_property(
                "cmake_target_aliases", ["STDEXEC::stdexec"]
            )
            if self.options.build_modules:
                self.cpp_info.components["stdexec"].libs = ["stdexec"]
                self.cpp_info.components["stdexec"].defines = ["STDEXEC_BUILD_MODULES=1"]

            self.cpp_info.components["parallel_scheduler"].libs = ["parallel_scheduler"]
            self.cpp_info.components["parallel_scheduler"].set_property(
                "cmake_target_name", "STDEXEC::parallel_scheduler"
            )
            self.cpp_info.components["parallel_scheduler"].requires = ["stdexec"]
        else:
            if self.options.build_modules:
                self.cpp_info.libs = ["stdexec"]
                self.cpp_info.defines = ["STDEXEC_BUILD_MODULES=1"]
