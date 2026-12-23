# Register each non-cache Python spec in Catch2. Cache-backed specs retain their
# existing explicit cases (including the bounded AccountLeveler matrix).
set(STDLIB_SPEC_CASES "")
foreach(group IN ITEMS plain ported quests slow)
    if(group STREQUAL "plain")
        set(folder "tests/Stdlib")
        set(tags "[Stdlib][PlainSpec]")
        set(runner "RunPlainSpec")
    else()
        set(folder "tests/Stdlib/rs2b0t")
        if(group STREQUAL "quests" OR group STREQUAL "slow")
            string(APPEND folder "/${group}")
        endif()
        set(tags "[Stdlib][PortedSpec]")
        set(timeout "60s")
        if(group STREQUAL "slow")
            set(tags "[.][Slow][PortedSpec]")
            set(timeout "1h")
        endif()
        set(runner "RunPortedSpec")
    endif()

    file(GLOB specs RELATIVE "${CMAKE_CURRENT_SOURCE_DIR}"
        CONFIGURE_DEPENDS "${CMAKE_CURRENT_SOURCE_DIR}/${folder}/test_*.py")
    if(group STREQUAL "ported")
        # These measured watchdog failures have checked scenario cases instead.
        list(REMOVE_ITEM specs
            "tests/Stdlib/rs2b0t/test_account_leveler_integration.py"
            "tests/Stdlib/rs2b0t/test_account_leveler_members_combat.py")
    endif()
    list(SORT specs)
    foreach(spec IN LISTS specs)
        string(REGEX REPLACE "^tests/Stdlib/" "" relative "${spec}")
        string(APPEND STDLIB_SPEC_CASES
            "TEST_CASE(\"Python spec: ${relative}\", \"${tags}\")\n{\n    ${runner}(\"${relative}\"")
        if(NOT group STREQUAL "plain")
            string(APPEND STDLIB_SPEC_CASES ", ${timeout}")
        elseif(relative STREQUAL "test_quest_engine_edge_workflows.py")
            # The first engine fixture imports the full quest registry. Windows
            # Debug builds exceed the ordinary one-second call budget here.
            string(APPEND STDLIB_SPEC_CASES ", 10s")
        endif()
        string(APPEND STDLIB_SPEC_CASES ");\n}\n\n")
    endforeach()
endforeach()
file(CONFIGURE OUTPUT "${CMAKE_CURRENT_BINARY_DIR}/generated/StdlibSpecs.inc"
    CONTENT "${STDLIB_SPEC_CASES}" @ONLY)
target_include_directories(${PROJECT_NAME}Tests PRIVATE "${CMAKE_CURRENT_BINARY_DIR}/generated")

file(GLOB walker_specs RELATIVE "${CMAKE_CURRENT_SOURCE_DIR}/tests/Stdlib/rs2b0t/nav"
    CONFIGURE_DEPENDS "${CMAKE_CURRENT_SOURCE_DIR}/tests/Stdlib/rs2b0t/nav/test_*.py")
list(REMOVE_ITEM walker_specs "test_account_leveler_cache.py")
list(SORT walker_specs)
set(WALKER_SPEC_CASES "")
foreach(spec IN LISTS walker_specs)
    string(APPEND WALKER_SPEC_CASES "WALKER_DATA_SPEC(\"${spec}\")\n")
endforeach()
file(CONFIGURE OUTPUT "${CMAKE_CURRENT_BINARY_DIR}/generated/WalkerSpecs.inc"
    CONTENT "${WALKER_SPEC_CASES}" @ONLY)
