"""
6-month C++ curriculum (26 weeks, ~130 lesson days + review days).

Each week has 7 days:
  - days 1-5: lesson days (indexed entries in the lessons list)
  - day 6: review / quiz day (uses the week's topics)
  - day 7: rest / spaced-repetition challenge

Total curriculum days tracked: 26 * 7 = 182 days.
After day 182, the curriculum wraps back to day 1 (or keeps going as review).
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Literal

DayType = Literal["lesson", "review", "rest"]

FOCUS_TAGS = {
    "cpp_core": "Core Modern C++",
    "performance": "Performance & Systems",
    "systems": "Systems Programming",
    "interviews": "Interview Prep",
    "stl": "STL Deep Dive",
    "concurrency": "Concurrency",
}


@dataclass
class LessonDay:
    day_index: int          # 1-based absolute day index
    week: int               # 1-based week
    day_in_week: int        # 1–7
    day_type: DayType
    title: str
    topics: list[str]       # subtopics / keywords for the lesson
    focus_tags: list[str]   # which focus areas this belongs to
    references: list[str]   # curated reference URLs
    review_of: list[str] = field(default_factory=list)  # titles reviewed (review days)


# ---------------------------------------------------------------------------
# Reference pool (used inline in lessons)
# ---------------------------------------------------------------------------
REF = {
    "cppreference_value_categories": "https://en.cppreference.com/w/cpp/language/value_category",
    "cppreference_decltype": "https://en.cppreference.com/w/cpp/language/decltype",
    "cppreference_move": "https://en.cppreference.com/w/cpp/language/move_constructor",
    "cppreference_raii": "https://en.cppreference.com/w/cpp/language/raii",
    "cppreference_templates": "https://en.cppreference.com/w/cpp/language/templates",
    "cppreference_concepts": "https://en.cppreference.com/w/cpp/language/constraints",
    "cppreference_ranges": "https://en.cppreference.com/w/cpp/ranges",
    "cppreference_coroutines": "https://en.cppreference.com/w/cpp/language/coroutines",
    "cppreference_memory": "https://en.cppreference.com/w/cpp/memory",
    "cppreference_algorithms": "https://en.cppreference.com/w/cpp/algorithm",
    "cppreference_containers": "https://en.cppreference.com/w/cpp/container",
    "cppreference_thread": "https://en.cppreference.com/w/cpp/thread",
    "cppreference_atomic": "https://en.cppreference.com/w/cpp/atomic/atomic",
    "cppreference_string": "https://en.cppreference.com/w/cpp/string/basic_string",
    "cppreference_string_view": "https://en.cppreference.com/w/cpp/string/basic_string_view",
    "cppreference_optional": "https://en.cppreference.com/w/cpp/utility/optional",
    "cppreference_variant": "https://en.cppreference.com/w/cpp/utility/variant",
    "cppreference_span": "https://en.cppreference.com/w/cpp/container/span",
    "cppreference_smart_ptr": "https://en.cppreference.com/w/cpp/memory/unique_ptr",
    "cppreference_lambda": "https://en.cppreference.com/w/cpp/language/lambda",
    "cppreference_constexpr": "https://en.cppreference.com/w/cpp/language/constexpr",
    "cppreference_noexcept": "https://en.cppreference.com/w/cpp/language/noexcept_spec",
    "cppreference_ub": "https://en.cppreference.com/w/cpp/language/ub",
    "cppreference_value_init": "https://en.cppreference.com/w/cpp/language/value_initialization",
    "cppreference_copy_elision": "https://en.cppreference.com/w/cpp/language/copy_elision",
    "cppreference_structured_bindings": "https://en.cppreference.com/w/cpp/language/structured_binding",
    "cppreference_fold": "https://en.cppreference.com/w/cpp/language/fold",
    "cppreference_if_constexpr": "https://en.cppreference.com/w/cpp/language/if",
    "cppreference_pmr": "https://en.cppreference.com/w/cpp/memory/memory_resource",
    "isocpp_guidelines": "https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines",
    "isocpp_faq": "https://isocpp.org/faq",
    "isocpp_blog": "https://isocpp.org/blog",
    "abseil_totw": "https://abseil.io/tips/",
    "fluentcpp_raii": "https://www.fluentcpp.com/2018/08/24/how-to-put-non-copyable-objects-in-stl-containers/",
    "modernescpp_move": "https://www.modernescpp.com/index.php/c-move-semantics",
    "modernescpp_templates": "https://www.modernescpp.com/index.php/templates",
    "modernescpp_concurrency": "https://www.modernescpp.com/index.php/concurrency",
    "modernescpp_memory_model": "https://www.modernescpp.com/index.php/c-memory-model",
    "cppcon_talks": "https://www.youtube.com/user/CppCon",
    "cmake_docs": "https://cmake.org/cmake/help/latest/",
    "clang_sanitizers": "https://clang.llvm.org/docs/AddressSanitizer.html",
    "google_perf": "https://google.github.io/googletest/",
    "herb_sutter_blog": "https://herbsutter.com/",
    "scott_meyers_effective": "https://www.aristeia.com/books.html",
    "cplusplus_com_stl": "https://cplusplus.com/reference/stl/",
    "gcc_inline_asm": "https://gcc.gnu.org/onlinedocs/gcc/Using-Assembly-Language-with-C.html",
    "perf_wiki": "https://perfwiki.github.io/main/",
    "agner_fog": "https://www.agner.org/optimize/",
}


def _refs(*keys: str) -> list[str]:
    return [REF[k] for k in keys if k in REF]


# ---------------------------------------------------------------------------
# Curriculum data
# ---------------------------------------------------------------------------
# Structure: each entry = one lesson day.
# We have 5 lesson days per week (days 1-5); days 6-7 are auto-generated review/rest.
# 26 weeks × 5 lessons = 130 lesson entries below.

_LESSON_DATA: list[dict] = [
    # =========================================================
    # WEEK 1 – Value Categories & Object Lifetime Foundations
    # =========================================================
    {
        "week": 1, "dow": 1,
        "title": "lvalue, rvalue, and xvalue: The Value Category Taxonomy",
        "topics": ["value categories", "lvalue", "rvalue", "prvalue", "glvalue", "xvalue", "decltype"],
        "tags": ["cpp_core"],
        "refs": _refs("cppreference_value_categories", "cppreference_decltype", "isocpp_guidelines", "modernescpp_move"),
    },
    {
        "week": 1, "dow": 2,
        "title": "Move Semantics: Moving Resources Instead of Copying",
        "topics": ["move constructor", "move assignment", "std::move", "moved-from state", "rule of five"],
        "tags": ["cpp_core", "performance"],
        "refs": _refs("cppreference_move", "modernescpp_move", "isocpp_guidelines"),
    },
    {
        "week": 1, "dow": 3,
        "title": "Copy Elision, RVO, and NRVO",
        "topics": ["copy elision", "RVO", "NRVO", "guaranteed copy elision C++17", "prvalue materialisation"],
        "tags": ["cpp_core", "performance"],
        "refs": _refs("cppreference_copy_elision", "isocpp_guidelines", "herb_sutter_blog"),
    },
    {
        "week": 1, "dow": 4,
        "title": "RAII: Resource Acquisition Is Initialization",
        "topics": ["RAII", "destructors", "scope guards", "unique ownership", "ScopeGuard pattern"],
        "tags": ["cpp_core", "systems"],
        "refs": _refs("cppreference_raii", "isocpp_guidelines", "abseil_totw"),
    },
    {
        "week": 1, "dow": 5,
        "title": "const Correctness and Immutability in C++",
        "topics": ["const", "constexpr", "const member functions", "mutable", "const_cast dangers"],
        "tags": ["cpp_core"],
        "refs": _refs("cppreference_constexpr", "isocpp_guidelines", "isocpp_faq"),
    },
    # =========================================================
    # WEEK 2 – References, Pointers, and Ownership
    # =========================================================
    {
        "week": 2, "dow": 1,
        "title": "References vs Pointers: Lifetime, Aliasing, and Rebinding",
        "topics": ["lvalue references", "rvalue references", "pointer arithmetic", "aliasing rules", "reference semantics"],
        "tags": ["cpp_core"],
        "refs": _refs("isocpp_guidelines", "cppreference_ub", "isocpp_faq"),
    },
    {
        "week": 2, "dow": 2,
        "title": "Smart Pointers: unique_ptr, shared_ptr, weak_ptr",
        "topics": ["unique_ptr", "shared_ptr", "weak_ptr", "custom deleters", "make_unique", "make_shared", "reference cycles"],
        "tags": ["cpp_core", "systems"],
        "refs": _refs("cppreference_smart_ptr", "isocpp_guidelines", "abseil_totw"),
    },
    {
        "week": 2, "dow": 3,
        "title": "Avoiding shared_ptr Abuse: Ownership Models",
        "topics": ["ownership clarity", "observer pattern without shared_ptr", "arena/pool ownership", "weak_ptr vs raw observer"],
        "tags": ["cpp_core", "systems", "interviews"],
        "refs": _refs("isocpp_guidelines", "herb_sutter_blog", "abseil_totw"),
    },
    {
        "week": 2, "dow": 4,
        "title": "Dangling References and Use-After-Free: The Lifetime Hazards",
        "topics": ["dangling pointer", "use-after-free", "lifetime extension", "temporary materialization", "ASan detection"],
        "tags": ["cpp_core", "systems"],
        "refs": _refs("cppreference_ub", "clang_sanitizers", "isocpp_guidelines"),
    },
    {
        "week": 2, "dow": 5,
        "title": "std::string_view and std::span: Non-Owning References",
        "topics": ["string_view", "span", "non-owning views", "dangling view hazards", "C++20 span"],
        "tags": ["cpp_core", "stl", "performance"],
        "refs": _refs("cppreference_string_view", "cppreference_span", "abseil_totw"),
    },
    # =========================================================
    # WEEK 3 – Templates I: Fundamentals
    # =========================================================
    {
        "week": 3, "dow": 1,
        "title": "Function Templates and Template Argument Deduction",
        "topics": ["function templates", "template argument deduction", "explicit instantiation", "type deduction rules"],
        "tags": ["cpp_core", "stl"],
        "refs": _refs("cppreference_templates", "modernescpp_templates", "isocpp_guidelines"),
    },
    {
        "week": 3, "dow": 2,
        "title": "Class Templates, Partial Specialization, and Full Specialization",
        "topics": ["class templates", "partial specialization", "full specialization", "template parameters: type/non-type/template"],
        "tags": ["cpp_core", "stl"],
        "refs": _refs("cppreference_templates", "modernescpp_templates"),
    },
    {
        "week": 3, "dow": 3,
        "title": "Variadic Templates and Fold Expressions",
        "topics": ["variadic templates", "parameter packs", "fold expressions", "recursive template expansion", "std::tuple basics"],
        "tags": ["cpp_core", "stl"],
        "refs": _refs("cppreference_fold", "cppreference_templates", "modernescpp_templates"),
    },
    {
        "week": 3, "dow": 4,
        "title": "SFINAE and enable_if: Conditional Template Instantiation",
        "topics": ["SFINAE", "enable_if", "substitution failure", "type_traits", "overload resolution with SFINAE"],
        "tags": ["cpp_core"],
        "refs": _refs("cppreference_templates", "modernescpp_templates", "isocpp_guidelines"),
    },
    {
        "week": 3, "dow": 5,
        "title": "Type Traits and the &lt;type_traits&gt; Header",
        "topics": ["is_same", "is_base_of", "decay", "conditional", "remove_reference", "enable_if", "void_t"],
        "tags": ["cpp_core", "stl"],
        "refs": _refs("cppreference_templates", "modernescpp_templates"),
    },
    # =========================================================
    # WEEK 4 – Templates II: Concepts and Policy-Based Design
    # =========================================================
    {
        "week": 4, "dow": 1,
        "title": "C++20 Concepts: Writing and Using Constraints",
        "topics": ["requires clause", "concept keyword", "constraint expressions", "concept subsumption", "abbreviated function templates"],
        "tags": ["cpp_core"],
        "refs": _refs("cppreference_concepts", "isocpp_guidelines", "modernescpp_templates"),
    },
    {
        "week": 4, "dow": 2,
        "title": "if constexpr and Compile-Time Branching",
        "topics": ["if constexpr", "compile-time branching", "constexpr if vs SFINAE", "discarded statements"],
        "tags": ["cpp_core"],
        "refs": _refs("cppreference_if_constexpr", "cppreference_constexpr", "modernescpp_templates"),
    },
    {
        "week": 4, "dow": 3,
        "title": "Template Metaprogramming Patterns: Compile-Time Computations",
        "topics": ["TMP", "constexpr functions", "integral_constant", "type lists", "recursive TMP vs fold expressions"],
        "tags": ["cpp_core"],
        "refs": _refs("cppreference_templates", "modernescpp_templates", "isocpp_faq"),
    },
    {
        "week": 4, "dow": 4,
        "title": "Policy-Based Design and the Curiously Recurring Template Pattern (CRTP)",
        "topics": ["CRTP", "static polymorphism", "policy classes", "mixin pattern", "zero-cost abstractions"],
        "tags": ["cpp_core", "performance"],
        "refs": _refs("modernescpp_templates", "isocpp_guidelines", "herb_sutter_blog"),
    },
    {
        "week": 4, "dow": 5,
        "title": "Lambda Expressions: Captures, Generic Lambdas, and Immediately Invoked",
        "topics": ["lambda captures", "mutable lambda", "generic lambda", "IIFE", "std::function overhead", "recursive lambda"],
        "tags": ["cpp_core", "stl"],
        "refs": _refs("cppreference_lambda", "isocpp_guidelines", "abseil_totw"),
    },
    # =========================================================
    # WEEK 5 – STL Containers Deep Dive
    # =========================================================
    {
        "week": 5, "dow": 1,
        "title": "std::vector: Memory Layout, Reallocation, and Iteration Invalidation",
        "topics": ["vector internals", "capacity vs size", "reallocation", "iterator invalidation", "reserve", "emplace_back vs push_back"],
        "tags": ["stl", "performance"],
        "refs": _refs("cppreference_containers", "isocpp_guidelines", "abseil_totw"),
    },
    {
        "week": 5, "dow": 2,
        "title": "std::deque, std::list, std::forward_list: When and Why",
        "topics": ["deque internals", "linked list tradeoffs", "cache effects", "splice", "stable references"],
        "tags": ["stl", "performance"],
        "refs": _refs("cppreference_containers", "agner_fog", "isocpp_guidelines"),
    },
    {
        "week": 5, "dow": 3,
        "title": "Associative Containers: map, set, unordered_map, unordered_set",
        "topics": ["red-black tree", "hash table", "load factor", "custom hash", "heterogeneous lookup C++14/20"],
        "tags": ["stl", "performance", "interviews"],
        "refs": _refs("cppreference_containers", "abseil_totw", "isocpp_guidelines"),
    },
    {
        "week": 5, "dow": 4,
        "title": "std::array, std::tuple, std::pair, and Structured Bindings",
        "topics": ["std::array", "tuple", "pair", "structured bindings C++17", "get<>", "tie"],
        "tags": ["stl", "cpp_core"],
        "refs": _refs("cppreference_structured_bindings", "cppreference_containers", "isocpp_guidelines"),
    },
    {
        "week": 5, "dow": 5,
        "title": "Small String Optimization (SSO) and String Internals",
        "topics": ["SSO", "string internals", "heap allocation avoidance", "string_view vs string", "string interning"],
        "tags": ["stl", "performance"],
        "refs": _refs("cppreference_string", "cppreference_string_view", "abseil_totw"),
    },
    # =========================================================
    # WEEK 6 – STL Algorithms and Iterators
    # =========================================================
    {
        "week": 6, "dow": 1,
        "title": "Iterator Categories and Iterator Traits",
        "topics": ["input/output/forward/bidirectional/random-access iterators", "iterator_traits", "iterator tags", "sentinel concept"],
        "tags": ["stl"],
        "refs": _refs("cppreference_algorithms", "cppreference_containers", "isocpp_guidelines"),
    },
    {
        "week": 6, "dow": 2,
        "title": "Core STL Algorithms: sort, find, transform, accumulate",
        "topics": ["std::sort", "std::stable_sort", "std::find_if", "std::transform", "std::accumulate", "complexity guarantees"],
        "tags": ["stl", "performance", "interviews"],
        "refs": _refs("cppreference_algorithms", "isocpp_guidelines"),
    },
    {
        "week": 6, "dow": 3,
        "title": "Advanced Algorithms: partition, nth_element, inplace_merge",
        "topics": ["std::partition", "std::nth_element", "std::inplace_merge", "std::lower_bound", "std::upper_bound", "binary search algorithms"],
        "tags": ["stl", "interviews"],
        "refs": _refs("cppreference_algorithms", "isocpp_guidelines"),
    },
    {
        "week": 6, "dow": 4,
        "title": "C++20 Ranges: Lazy Pipelines and Views",
        "topics": ["std::views", "std::ranges", "lazy evaluation", "range adaptors", "ranges::sort", "views::filter views::transform"],
        "tags": ["stl", "cpp_core"],
        "refs": _refs("cppreference_ranges", "isocpp_guidelines", "isocpp_blog"),
    },
    {
        "week": 6, "dow": 5,
        "title": "Custom Iterators and Range-Based for Loop Internals",
        "topics": ["custom iterator", "begin/end free functions", "range-based for internals", "sentinel types"],
        "tags": ["stl", "cpp_core"],
        "refs": _refs("cppreference_algorithms", "cppreference_ranges", "isocpp_guidelines"),
    },
    # =========================================================
    # WEEK 7 – Error Handling
    # =========================================================
    {
        "week": 7, "dow": 1,
        "title": "Exceptions: Stack Unwinding, RAII, and Exception Safety Guarantees",
        "topics": ["exception handling", "stack unwinding", "RAII + exceptions", "basic/strong/nothrow guarantee", "exception specifications"],
        "tags": ["cpp_core", "systems"],
        "refs": _refs("cppreference_noexcept", "isocpp_guidelines", "herb_sutter_blog"),
    },
    {
        "week": 7, "dow": 2,
        "title": "noexcept: When and Why to Use It",
        "topics": ["noexcept specifier", "noexcept operator", "conditional noexcept", "move operations and noexcept", "performance implications"],
        "tags": ["cpp_core", "performance"],
        "refs": _refs("cppreference_noexcept", "isocpp_guidelines", "modernescpp_move"),
    },
    {
        "week": 7, "dow": 3,
        "title": "Error Codes vs Exceptions: Design Tradeoffs",
        "topics": ["std::error_code", "std::error_category", "errno", "exceptions vs error codes", "system_error"],
        "tags": ["cpp_core", "systems"],
        "refs": _refs("isocpp_guidelines", "abseil_totw", "herb_sutter_blog"),
    },
    {
        "week": 7, "dow": 4,
        "title": "std::optional, std::expected (C++23), and Monadic Error Handling",
        "topics": ["std::optional", "std::expected C++23", "value_or", "transform/and_then", "error propagation without exceptions"],
        "tags": ["cpp_core", "stl"],
        "refs": _refs("cppreference_optional", "isocpp_guidelines", "isocpp_blog"),
    },
    {
        "week": 7, "dow": 5,
        "title": "std::variant and std::visit: Type-Safe Unions",
        "topics": ["std::variant", "std::visit", "std::monostate", "overloaded visitor pattern", "discriminated unions"],
        "tags": ["cpp_core", "stl"],
        "refs": _refs("cppreference_variant", "isocpp_guidelines", "abseil_totw"),
    },
    # =========================================================
    # WEEK 8 – Memory Model and Allocators
    # =========================================================
    {
        "week": 8, "dow": 1,
        "title": "C++ Memory Model: Stack, Heap, Static, and Thread-Local Storage",
        "topics": ["stack memory", "heap memory", "static storage duration", "thread_local", "alignment"],
        "tags": ["cpp_core", "systems", "performance"],
        "refs": _refs("cppreference_memory", "isocpp_guidelines"),
    },
    {
        "week": 8, "dow": 2,
        "title": "Custom Allocators and std::pmr (Polymorphic Memory Resources)",
        "topics": ["std::allocator", "custom allocator interface", "std::pmr::memory_resource", "monotonic_buffer_resource", "pool_resource"],
        "tags": ["cpp_core", "performance", "systems"],
        "refs": _refs("cppreference_pmr", "cppreference_memory", "isocpp_guidelines"),
    },
    {
        "week": 8, "dow": 3,
        "title": "Placement New, Aligned Storage, and Low-Level Object Construction",
        "topics": ["placement new", "std::aligned_storage", "std::launder", "object lifetime in raw storage", "in-place construction"],
        "tags": ["cpp_core", "systems"],
        "refs": _refs("cppreference_memory", "cppreference_value_init", "isocpp_guidelines"),
    },
    {
        "week": 8, "dow": 4,
        "title": "Memory Layout: Padding, Alignment, and Cache Lines",
        "topics": ["struct padding", "alignas", "alignof", "cache line size", "false sharing", "data locality"],
        "tags": ["performance", "systems"],
        "refs": _refs("agner_fog", "isocpp_guidelines", "cppreference_memory"),
    },
    {
        "week": 8, "dow": 5,
        "title": "Stack Allocation Tricks: alloca, VLAs, and alloca Alternatives",
        "topics": ["alloca risks", "stack arrays", "std::array vs VLA", "small buffer optimization pattern"],
        "tags": ["systems", "performance"],
        "refs": _refs("isocpp_guidelines", "cppreference_memory", "clang_sanitizers"),
    },
    # =========================================================
    # WEEK 9 – Concurrency I: Threads and Synchronization Primitives
    # =========================================================
    {
        "week": 9, "dow": 1,
        "title": "std::thread, std::jthread, and Thread Lifecycle",
        "topics": ["std::thread", "std::jthread C++20", "joinable/detach", "thread RAII wrapper", "thread exceptions"],
        "tags": ["concurrency"],
        "refs": _refs("cppreference_thread", "modernescpp_concurrency", "isocpp_guidelines"),
    },
    {
        "week": 9, "dow": 2,
        "title": "Mutexes, Lock Guards, and Avoiding Deadlocks",
        "topics": ["std::mutex", "std::unique_lock", "std::lock_guard", "std::scoped_lock", "deadlock avoidance", "std::lock"],
        "tags": ["concurrency"],
        "refs": _refs("cppreference_thread", "modernescpp_concurrency", "isocpp_guidelines"),
    },
    {
        "week": 9, "dow": 3,
        "title": "Condition Variables and Producer-Consumer Patterns",
        "topics": ["std::condition_variable", "wait/notify", "spurious wakeups", "producer-consumer", "bounded queue"],
        "tags": ["concurrency"],
        "refs": _refs("cppreference_thread", "modernescpp_concurrency"),
    },
    {
        "week": 9, "dow": 4,
        "title": "std::atomic and the C++ Memory Model",
        "topics": ["std::atomic", "atomic operations", "compare_exchange", "memory_order", "sequential consistency", "acquire-release"],
        "tags": ["concurrency", "performance"],
        "refs": _refs("cppreference_atomic", "modernescpp_memory_model", "modernescpp_concurrency"),
    },
    {
        "week": 9, "dow": 5,
        "title": "Lock-Free Data Structures: Concepts and Pitfalls",
        "topics": ["lock-free queue", "ABA problem", "hazard pointers concept", "CAS loops", "when to prefer lock-free"],
        "tags": ["concurrency", "performance"],
        "refs": _refs("cppreference_atomic", "modernescpp_memory_model", "isocpp_guidelines"),
    },
    # =========================================================
    # WEEK 10 – Concurrency II: Higher-Level Abstractions
    # =========================================================
    {
        "week": 10, "dow": 1,
        "title": "Thread Pools: Design and Implementation",
        "topics": ["thread pool", "work queue", "task stealing", "std::future with pool", "shutdown strategy"],
        "tags": ["concurrency", "performance", "systems"],
        "refs": _refs("modernescpp_concurrency", "cppreference_thread", "isocpp_guidelines"),
    },
    {
        "week": 10, "dow": 2,
        "title": "std::future, std::promise, and std::async",
        "topics": ["std::future", "std::promise", "std::async", "std::packaged_task", "launch policy", "shared_future"],
        "tags": ["concurrency"],
        "refs": _refs("cppreference_thread", "modernescpp_concurrency", "isocpp_guidelines"),
    },
    {
        "week": 10, "dow": 3,
        "title": "Parallel Algorithms in C++17: std::execution",
        "topics": ["parallel algorithms", "std::execution::par", "std::execution::par_unseq", "when to use", "race conditions in parallel algorithms"],
        "tags": ["concurrency", "performance", "stl"],
        "refs": _refs("cppreference_algorithms", "isocpp_blog", "isocpp_guidelines"),
    },
    {
        "week": 10, "dow": 4,
        "title": "Coroutines in C++20: co_await, co_yield, co_return",
        "topics": ["coroutines C++20", "co_await", "co_yield", "promise_type", "coroutine_handle", "lazy generator"],
        "tags": ["cpp_core", "concurrency"],
        "refs": _refs("cppreference_coroutines", "isocpp_blog", "modernescpp_concurrency"),
    },
    {
        "week": 10, "dow": 5,
        "title": "Data Races, UB in Concurrent Code, and TSan",
        "topics": ["data race", "UB in concurrent code", "ThreadSanitizer", "race-free idioms", "atomic vs mutex tradeoffs"],
        "tags": ["concurrency", "systems"],
        "refs": _refs("clang_sanitizers", "modernescpp_memory_model", "cppreference_ub"),
    },
    # =========================================================
    # WEEK 11 – Performance I: Profiling and Cache Efficiency
    # =========================================================
    {
        "week": 11, "dow": 1,
        "title": "Performance Mindset: Measure First, Optimize Second",
        "topics": ["profiling workflow", "perf tool", "sampling vs instrumentation", "flamegraphs", "avoid premature optimization"],
        "tags": ["performance"],
        "refs": _refs("perf_wiki", "agner_fog", "isocpp_guidelines"),
    },
    {
        "week": 11, "dow": 2,
        "title": "CPU Caches: L1/L2/L3, Cache Misses, and Data Locality",
        "topics": ["cache hierarchy", "cache miss cost", "data-oriented design", "AoS vs SoA", "prefetching"],
        "tags": ["performance", "systems"],
        "refs": _refs("agner_fog", "perf_wiki", "isocpp_guidelines"),
    },
    {
        "week": 11, "dow": 3,
        "title": "Branch Prediction: Predictable vs Unpredictable Branches",
        "topics": ["branch prediction", "branch misprediction cost", "likely/unlikely hints C++20", "branchless code", "CMOV"],
        "tags": ["performance"],
        "refs": _refs("agner_fog", "isocpp_guidelines"),
    },
    {
        "week": 11, "dow": 4,
        "title": "SIMD Awareness: Vectorization by the Compiler",
        "topics": ["auto-vectorization", "SIMD basics", "compiler hints", "alignment for SIMD", "avoid vectorization killers"],
        "tags": ["performance"],
        "refs": _refs("agner_fog", "gcc_inline_asm", "isocpp_guidelines"),
    },
    {
        "week": 11, "dow": 5,
        "title": "Inlining, LTO, PGO: Compiler Optimization Techniques",
        "topics": ["inlining heuristics", "link-time optimization", "profile-guided optimization", "compiler flags -O2 -O3", "benchmark-driven tuning"],
        "tags": ["performance", "systems"],
        "refs": _refs("agner_fog", "isocpp_guidelines", "cmake_docs"),
    },
    # =========================================================
    # WEEK 12 – Build Tooling and Sanitizers
    # =========================================================
    {
        "week": 12, "dow": 1,
        "title": "CMake: Modern CMake Targets and Properties",
        "topics": ["CMakeLists.txt", "add_library/add_executable", "target_link_libraries", "interface/public/private", "find_package"],
        "tags": ["systems"],
        "refs": _refs("cmake_docs", "isocpp_guidelines"),
    },
    {
        "week": 12, "dow": 2,
        "title": "CMake: Dependencies, FetchContent, and vcpkg/Conan Overview",
        "topics": ["FetchContent", "ExternalProject", "vcpkg basics", "conan basics", "package managers for C++"],
        "tags": ["systems"],
        "refs": _refs("cmake_docs"),
    },
    {
        "week": 12, "dow": 3,
        "title": "AddressSanitizer (ASan) and UndefinedBehaviorSanitizer (UBSan)",
        "topics": ["ASan", "UBSan", "memory safety", "detecting UB", "sanitizer flags", "when to run sanitizers"],
        "tags": ["systems"],
        "refs": _refs("clang_sanitizers", "isocpp_guidelines"),
    },
    {
        "week": 12, "dow": 4,
        "title": "ThreadSanitizer (TSan) and MemorySanitizer (MSan)",
        "topics": ["TSan", "MSan", "detecting data races", "uninitialized memory", "sanitizer overhead"],
        "tags": ["systems", "concurrency"],
        "refs": _refs("clang_sanitizers", "modernescpp_concurrency"),
    },
    {
        "week": 12, "dow": 5,
        "title": "Static Analysis: clang-tidy, cppcheck, and Compiler Warnings",
        "topics": ["clang-tidy", "cppcheck", "-Wall -Wextra -Wpedantic", "static analysis in CI", "clang-tidy checks"],
        "tags": ["systems"],
        "refs": _refs("isocpp_guidelines", "cmake_docs", "clang_sanitizers"),
    },
    # =========================================================
    # WEEK 13 – Undefined Behavior Deep Dive
    # =========================================================
    {
        "week": 13, "dow": 1,
        "title": "Undefined Behavior: What It Is and Why It Matters",
        "topics": ["UB taxonomy", "signed overflow", "null dereference", "out-of-bounds access", "compiler UB assumptions"],
        "tags": ["cpp_core", "systems"],
        "refs": _refs("cppreference_ub", "isocpp_guidelines", "clang_sanitizers"),
    },
    {
        "week": 13, "dow": 2,
        "title": "Strict Aliasing Rule and Type Punning",
        "topics": ["strict aliasing", "type punning", "memcpy-based punning", "std::bit_cast C++20", "-fno-strict-aliasing"],
        "tags": ["cpp_core", "systems"],
        "refs": _refs("cppreference_ub", "isocpp_guidelines", "clang_sanitizers"),
    },
    {
        "week": 13, "dow": 3,
        "title": "Integer Overflow, Underflow, and Arithmetic UB",
        "topics": ["signed overflow UB", "unsigned wraparound", "shift UB", "safe integer libraries", "checked arithmetic"],
        "tags": ["cpp_core", "systems"],
        "refs": _refs("cppreference_ub", "isocpp_guidelines"),
    },
    {
        "week": 13, "dow": 4,
        "title": "Sequence Points and Evaluation Order in C++17",
        "topics": ["evaluation order C++17", "sequence points", "i++ + i++ undefined", "operator<< ordering", "initialization order"],
        "tags": ["cpp_core"],
        "refs": _refs("cppreference_ub", "isocpp_guidelines", "isocpp_faq"),
    },
    {
        "week": 13, "dow": 5,
        "title": "Debugging UB: Tools, Techniques, and Reasoning",
        "topics": ["UBSan output", "compiler warnings for UB", "debug vs release UB", "reproduce minimally", "sanitizer-driven debugging"],
        "tags": ["cpp_core", "systems"],
        "refs": _refs("clang_sanitizers", "cppreference_ub", "isocpp_guidelines"),
    },
    # =========================================================
    # WEEK 14 – Object-Oriented C++ Revisited
    # =========================================================
    {
        "week": 14, "dow": 1,
        "title": "Virtual Functions, vtables, and Dynamic Dispatch Costs",
        "topics": ["vtable", "vptr", "virtual function overhead", "devirtualization", "final keyword", "pure virtual"],
        "tags": ["cpp_core", "performance"],
        "refs": _refs("isocpp_guidelines", "agner_fog", "isocpp_faq"),
    },
    {
        "week": 14, "dow": 2,
        "title": "Inheritance Pitfalls: Slicing, Diamond Inheritance, and virtual Destructors",
        "topics": ["object slicing", "diamond inheritance", "virtual inheritance", "virtual destructor rule", "base class interface design"],
        "tags": ["cpp_core"],
        "refs": _refs("isocpp_guidelines", "isocpp_faq", "herb_sutter_blog"),
    },
    {
        "week": 14, "dow": 3,
        "title": "Interfaces Without Inheritance: Type Erasure and duck typing",
        "topics": ["type erasure", "std::function", "std::any", "concept-based polymorphism", "duck typing in C++"],
        "tags": ["cpp_core", "performance"],
        "refs": _refs("isocpp_guidelines", "abseil_totw", "modernescpp_templates"),
    },
    {
        "week": 14, "dow": 4,
        "title": "Rule of Zero, Three, and Five: Special Member Function Rules",
        "topics": ["rule of zero", "rule of three", "rule of five", "compiler-generated specials", "= default vs = delete"],
        "tags": ["cpp_core"],
        "refs": _refs("isocpp_guidelines", "cppreference_move", "herb_sutter_blog"),
    },
    {
        "week": 14, "dow": 5,
        "title": "Operator Overloading: Best Practices and Pitfalls",
        "topics": ["operator overloading", "comparison operators C++20 spaceship", "operator<<", "hidden friend idiom", "symmetric operators"],
        "tags": ["cpp_core"],
        "refs": _refs("isocpp_guidelines", "isocpp_faq", "cppreference_templates"),
    },
    # =========================================================
    # WEEK 15 – Modern C++ Idioms
    # =========================================================
    {
        "week": 15, "dow": 1,
        "title": "Pimpl Idiom: ABI Stability and Compilation Firewalls",
        "topics": ["pimpl", "ABI stability", "compilation firewall", "unique_ptr pimpl", "incomplete types"],
        "tags": ["cpp_core", "systems"],
        "refs": _refs("isocpp_guidelines", "herb_sutter_blog", "abseil_totw"),
    },
    {
        "week": 15, "dow": 2,
        "title": "std::initializer_list: Pitfalls with Uniform Initialization",
        "topics": ["initializer_list", "brace initialization", "most vexing parse", "narrowing conversions", "vector vs initializer_list"],
        "tags": ["cpp_core", "stl"],
        "refs": _refs("isocpp_guidelines", "abseil_totw", "isocpp_faq"),
    },
    {
        "week": 15, "dow": 3,
        "title": "ADL (Argument-Dependent Lookup) and Name Lookup Rules",
        "topics": ["ADL", "Koenig lookup", "hidden friend", "name lookup phases", "two-phase lookup in templates"],
        "tags": ["cpp_core"],
        "refs": _refs("isocpp_guidelines", "isocpp_faq", "cppreference_templates"),
    },
    {
        "week": 15, "dow": 4,
        "title": "Perfect Forwarding and Universal References",
        "topics": ["forwarding references", "std::forward", "reference collapsing", "perfect forwarding in practice", "T&& is not always rvalue reference"],
        "tags": ["cpp_core", "stl"],
        "refs": _refs("cppreference_move", "cppreference_templates", "modernescpp_move"),
    },
    {
        "week": 15, "dow": 5,
        "title": "constexpr and consteval: Compile-Time Programming",
        "topics": ["constexpr functions", "consteval C++20", "constant expressions", "constexpr containers C++20", "compile-time strings"],
        "tags": ["cpp_core", "performance"],
        "refs": _refs("cppreference_constexpr", "isocpp_guidelines", "modernescpp_templates"),
    },
    # =========================================================
    # WEEK 16 – I/O, Serialization, and Networking Overview
    # =========================================================
    {
        "week": 16, "dow": 1,
        "title": "I/O Streams: Performance Pitfalls and Better Alternatives",
        "topics": ["iostream overhead", "sync_with_stdio", "tie", "printf vs cout", "fmtlib/std::format"],
        "tags": ["systems", "performance"],
        "refs": _refs("isocpp_guidelines", "abseil_totw"),
    },
    {
        "week": 16, "dow": 2,
        "title": "std::format and fmtlib: Modern String Formatting",
        "topics": ["std::format C++20", "fmtlib", "format specifiers", "compile-time format checking", "print vs cout"],
        "tags": ["cpp_core", "systems"],
        "refs": _refs("isocpp_blog", "isocpp_guidelines"),
    },
    {
        "week": 16, "dow": 3,
        "title": "Binary Serialization: memcpy, protobuf, flatbuffers (concepts)",
        "topics": ["binary serialization", "endianness", "std::bit_cast", "protocol buffers concept", "flatbuffers concept", "zero-copy"],
        "tags": ["systems", "performance"],
        "refs": _refs("isocpp_guidelines", "cppreference_memory"),
    },
    {
        "week": 16, "dow": 4,
        "title": "File I/O: std::filesystem and Memory-Mapped Files",
        "topics": ["std::filesystem C++17", "path operations", "mmap concept", "file I/O performance", "directory iteration"],
        "tags": ["systems"],
        "refs": _refs("isocpp_guidelines", "isocpp_blog"),
    },
    {
        "week": 16, "dow": 5,
        "title": "Networking Concepts for C++ Engineers (POSIX sockets, asio overview)",
        "topics": ["socket basics", "POSIX sockets", "non-blocking I/O", "select/poll/epoll concept", "asio async model concept"],
        "tags": ["systems"],
        "refs": _refs("isocpp_guidelines", "isocpp_blog"),
    },
    # =========================================================
    # WEEK 17 – Interview Patterns I: Classic Problems in C++
    # =========================================================
    {
        "week": 17, "dow": 1,
        "title": "Interview Pattern: Two Pointers and Sliding Window in C++",
        "topics": ["two pointers", "sliding window", "vector iteration", "STL usage", "complexity analysis in C++"],
        "tags": ["interviews", "stl"],
        "refs": _refs("cppreference_algorithms", "isocpp_guidelines"),
    },
    {
        "week": 17, "dow": 2,
        "title": "Interview Pattern: Hash Maps and Custom Hashing",
        "topics": ["unordered_map patterns", "custom hash", "hash collisions", "interview hash map problems", "frequency counting"],
        "tags": ["interviews", "stl"],
        "refs": _refs("cppreference_containers", "abseil_totw"),
    },
    {
        "week": 17, "dow": 3,
        "title": "Interview Pattern: Trees and Graphs with STL",
        "topics": ["binary tree with unique_ptr", "BFS/DFS in C++", "std::queue/stack usage", "adjacency list with vector"],
        "tags": ["interviews", "stl"],
        "refs": _refs("cppreference_containers", "cppreference_algorithms"),
    },
    {
        "week": 17, "dow": 4,
        "title": "Interview Pattern: Dynamic Programming in C++",
        "topics": ["DP with vector/array", "memoization with unordered_map", "bottom-up DP", "2D DP memory optimization"],
        "tags": ["interviews", "stl"],
        "refs": _refs("cppreference_containers", "isocpp_guidelines"),
    },
    {
        "week": 17, "dow": 5,
        "title": "Interview Pattern: String Manipulation in Modern C++",
        "topics": ["string_view efficiency", "string manipulation", "regex basics", "string parsing", "std::stringstream"],
        "tags": ["interviews", "stl"],
        "refs": _refs("cppreference_string", "cppreference_string_view", "isocpp_guidelines"),
    },
    # =========================================================
    # WEEK 18 – Interview Patterns II: C++-Specific Questions
    # =========================================================
    {
        "week": 18, "dow": 1,
        "title": "Classic C++ Interview: Memory Management and Smart Pointers Q&A",
        "topics": ["interview: smart pointer questions", "when to use what", "memory leak detection", "RAII in interviews"],
        "tags": ["interviews", "cpp_core"],
        "refs": _refs("isocpp_guidelines", "cppreference_smart_ptr"),
    },
    {
        "week": 18, "dow": 2,
        "title": "Classic C++ Interview: Concurrency and Thread Safety Q&A",
        "topics": ["interview: mutex questions", "singleton thread safety", "double-checked locking", "atomic usage in interviews"],
        "tags": ["interviews", "concurrency"],
        "refs": _refs("modernescpp_concurrency", "isocpp_guidelines"),
    },
    {
        "week": 18, "dow": 3,
        "title": "Classic C++ Interview: Virtual Functions and OOP Design Q&A",
        "topics": ["interview: vtable questions", "polymorphism tradeoffs", "interface design", "covariant return types"],
        "tags": ["interviews", "cpp_core"],
        "refs": _refs("isocpp_guidelines", "isocpp_faq"),
    },
    {
        "week": 18, "dow": 4,
        "title": "Classic C++ Interview: Templates and Compile-Time Q&A",
        "topics": ["interview: template questions", "SFINAE basics", "constexpr questions", "type deduction questions"],
        "tags": ["interviews", "cpp_core"],
        "refs": _refs("cppreference_templates", "isocpp_guidelines"),
    },
    {
        "week": 18, "dow": 5,
        "title": "System Design: Designing a C++ Component for a Recommendation Pipeline",
        "topics": ["system design for C++", "latency-sensitive service", "API design", "error propagation", "thread safety in components"],
        "tags": ["interviews", "systems", "performance"],
        "refs": _refs("isocpp_guidelines", "herb_sutter_blog"),
    },
    # =========================================================
    # WEEK 19 – Recommendation Systems Relevance I
    # =========================================================
    {
        "week": 19, "dow": 1,
        "title": "Latency and Throughput: The Performance Vocabulary of Rec Systems",
        "topics": ["p50/p99 latency", "throughput vs latency tradeoff", "queueing theory basics", "hot path optimization", "tail latency"],
        "tags": ["performance", "systems"],
        "refs": _refs("isocpp_guidelines", "agner_fog"),
    },
    {
        "week": 19, "dow": 2,
        "title": "Embedding Lookup and Dense Vector Operations in C++",
        "topics": ["embedding vectors", "dot product", "SIMD for dot product", "memory layout for embeddings", "batch lookup"],
        "tags": ["performance", "systems"],
        "refs": _refs("agner_fog", "isocpp_guidelines"),
    },
    {
        "week": 19, "dow": 3,
        "title": "Feature Engineering Pipeline: Efficient String and Categorical Processing",
        "topics": ["feature hashing", "string interning", "category encoding", "efficient string comparison", "cache-friendly feature stores"],
        "tags": ["performance", "systems"],
        "refs": _refs("abseil_totw", "agner_fog", "isocpp_guidelines"),
    },
    {
        "week": 19, "dow": 4,
        "title": "Priority Queues and Top-K Selection in C++",
        "topics": ["std::priority_queue", "nth_element for top-k", "heap operations", "partial_sort", "custom comparators"],
        "tags": ["stl", "performance", "interviews"],
        "refs": _refs("cppreference_algorithms", "cppreference_containers"),
    },
    {
        "week": 19, "dow": 5,
        "title": "Bloom Filters and Probabilistic Data Structures: C++ Perspective",
        "topics": ["bloom filter concept", "bitset for bloom filter", "false positive rates", "counting bloom filter", "use cases in rec systems"],
        "tags": ["performance", "systems"],
        "refs": _refs("cppreference_containers", "isocpp_guidelines"),
    },
    # =========================================================
    # WEEK 20 – Recommendation Systems Relevance II
    # =========================================================
    {
        "week": 20, "dow": 1,
        "title": "Batching and Vectorization for Inference in C++",
        "topics": ["request batching", "SIMD for batch inference", "memory pinning", "cache-oblivious algorithms", "batch size tradeoffs"],
        "tags": ["performance", "systems"],
        "refs": _refs("agner_fog", "isocpp_guidelines"),
    },
    {
        "week": 20, "dow": 2,
        "title": "Lock-Free Caches and Read-Heavy Workloads",
        "topics": ["read-heavy optimization", "RCU concept", "immutable data structures", "copy-on-write", "lock-free LRU concept"],
        "tags": ["concurrency", "performance"],
        "refs": _refs("modernescpp_memory_model", "modernescpp_concurrency", "isocpp_guidelines"),
    },
    {
        "week": 20, "dow": 3,
        "title": "gRPC / Protobuf in C++: Serialization Performance",
        "topics": ["protobuf C++", "arena allocation in protobuf", "zero-copy serialization", "gRPC service definition concept"],
        "tags": ["systems", "performance"],
        "refs": _refs("isocpp_guidelines"),
    },
    {
        "week": 20, "dow": 4,
        "title": "Observability: Metrics, Tracing, and Logging in C++ Services",
        "topics": ["structured logging", "metric counters", "distributed tracing concept", "OpenTelemetry concept", "low-overhead logging"],
        "tags": ["systems"],
        "refs": _refs("isocpp_guidelines", "abseil_totw"),
    },
    {
        "week": 20, "dow": 5,
        "title": "Safe Concurrency in Production: Patterns and Anti-Patterns",
        "topics": ["mutex granularity", "lock ordering", "reader-writer locks", "producer-consumer safe patterns", "concurrent queue implementations"],
        "tags": ["concurrency", "systems"],
        "refs": _refs("modernescpp_concurrency", "isocpp_guidelines"),
    },
    # =========================================================
    # WEEK 21 – Advanced STL and Ranges
    # =========================================================
    {
        "week": 21, "dow": 1,
        "title": "std::string: Internals, SSO Thresholds, and Move Efficiency",
        "topics": ["SSO implementation", "string move cost", "string::reserve", "copying vs moving strings", "string interning"],
        "tags": ["stl", "performance"],
        "refs": _refs("cppreference_string", "abseil_totw"),
    },
    {
        "week": 21, "dow": 2,
        "title": "std::unordered_map Internals and Performance Tuning",
        "topics": ["hash table buckets", "load factor tuning", "reserve for unordered_map", "robin hood hashing concept", "absl::flat_hash_map"],
        "tags": ["stl", "performance"],
        "refs": _refs("cppreference_containers", "abseil_totw", "agner_fog"),
    },
    {
        "week": 21, "dow": 3,
        "title": "Ranges Pipelines and Composability",
        "topics": ["ranges::views::filter", "ranges::views::transform", "ranges::views::take", "zip views C++23", "lazy vs eager evaluation"],
        "tags": ["stl", "cpp_core"],
        "refs": _refs("cppreference_ranges", "isocpp_blog"),
    },
    {
        "week": 21, "dow": 4,
        "title": "Allocator-Aware Containers and PMR for Zero-Allocation Paths",
        "topics": ["pmr::vector", "pmr::string", "monotonic_buffer_resource in practice", "stack allocation with PMR"],
        "tags": ["stl", "performance"],
        "refs": _refs("cppreference_pmr", "cppreference_memory", "isocpp_guidelines"),
    },
    {
        "week": 21, "dow": 5,
        "title": "std::flat_map and std::flat_set (C++23): Cache-Friendly Sorted Maps",
        "topics": ["flat_map C++23", "flat_set C++23", "sorted vector map", "when to use flat vs tree", "sequential access performance"],
        "tags": ["stl", "performance"],
        "refs": _refs("cppreference_containers", "isocpp_blog", "abseil_totw"),
    },
    # =========================================================
    # WEEK 22 – Large Codebase Conventions
    # =========================================================
    {
        "week": 22, "dow": 1,
        "title": "Header Organization, Include Guards, and Modules (C++20)",
        "topics": ["header guards", "pragma once", "forward declarations", "C++20 modules concept", "compilation times"],
        "tags": ["systems"],
        "refs": _refs("isocpp_guidelines", "cmake_docs"),
    },
    {
        "week": 22, "dow": 2,
        "title": "Namespace Design and Avoiding Pollution",
        "topics": ["namespace design", "inline namespaces", "anonymous namespaces", "using declarations", "ADL with namespaces"],
        "tags": ["cpp_core", "systems"],
        "refs": _refs("isocpp_guidelines", "abseil_totw"),
    },
    {
        "week": 22, "dow": 3,
        "title": "API Design: Strong Types, Opaque Types, and Type Safety",
        "topics": ["strong typedef", "BOOST_STRONG_TYPEDEF concept", "opaque types", "phantom types", "named parameter idiom"],
        "tags": ["cpp_core", "systems"],
        "refs": _refs("isocpp_guidelines", "abseil_totw", "herb_sutter_blog"),
    },
    {
        "week": 22, "dow": 4,
        "title": "Code Review Patterns: What to Look for in C++ PRs",
        "topics": ["code review checklist", "ownership clarity", "const correctness review", "exception safety review", "performance red flags"],
        "tags": ["systems", "interviews"],
        "refs": _refs("isocpp_guidelines", "abseil_totw"),
    },
    {
        "week": 22, "dow": 5,
        "title": "Testing C++ Code: Unit Tests, Mocking, and Test Design",
        "topics": ["Google Test", "test design", "mocking in C++", "testing templates", "testability-driven design"],
        "tags": ["systems"],
        "refs": _refs("google_perf", "isocpp_guidelines"),
    },
    # =========================================================
    # WEEK 23 – Advanced Patterns and Production Idioms
    # =========================================================
    {
        "week": 23, "dow": 1,
        "title": "Compile-Time Reflection Workarounds: Boost.Describe and Magic Enum",
        "topics": ["C++ reflection workarounds", "enum to string", "struct iteration tricks", "P2996 proposal preview"],
        "tags": ["cpp_core"],
        "refs": _refs("isocpp_blog", "isocpp_guidelines"),
    },
    {
        "week": 23, "dow": 2,
        "title": "The Builder Pattern and Named Parameters in Modern C++",
        "topics": ["builder pattern", "method chaining", "named parameters via struct", "designated initializers C++20"],
        "tags": ["cpp_core", "systems"],
        "refs": _refs("isocpp_guidelines", "abseil_totw"),
    },
    {
        "week": 23, "dow": 3,
        "title": "Signal/Slot and Observer Pattern in C++ without Overhead",
        "topics": ["observer pattern", "signal/slot", "std::function cost", "connection management", "thread-safe signals"],
        "tags": ["cpp_core", "performance"],
        "refs": _refs("isocpp_guidelines"),
    },
    {
        "week": 23, "dow": 4,
        "title": "State Machines in C++: enum class, std::variant, and Template FSMs",
        "topics": ["state machine", "enum state", "variant-based FSM", "template FSM", "state machine patterns in production"],
        "tags": ["cpp_core", "systems"],
        "refs": _refs("cppreference_variant", "isocpp_guidelines"),
    },
    {
        "week": 23, "dow": 5,
        "title": "Expression Templates and Lazy Evaluation for Math Pipelines",
        "topics": ["expression templates", "lazy evaluation", "Eigen/Blaze approach", "avoiding temporaries", "DSEL in C++"],
        "tags": ["cpp_core", "performance"],
        "refs": _refs("modernescpp_templates", "isocpp_guidelines", "agner_fog"),
    },
    # =========================================================
    # WEEK 24 – Concurrency III: Advanced Topics
    # =========================================================
    {
        "week": 24, "dow": 1,
        "title": "The C++ Memory Model In Depth: Happens-Before and Synchronizes-With",
        "topics": ["happens-before", "synchronizes-with", "release-acquire semantics", "memory_order_relaxed safe use", "Peterson's algorithm in C++"],
        "tags": ["concurrency"],
        "refs": _refs("modernescpp_memory_model", "cppreference_atomic"),
    },
    {
        "week": 24, "dow": 2,
        "title": "std::latch, std::barrier, and std::semaphore (C++20)",
        "topics": ["std::latch", "std::barrier", "std::counting_semaphore", "coordination primitives", "one-time barriers"],
        "tags": ["concurrency"],
        "refs": _refs("cppreference_thread", "modernescpp_concurrency"),
    },
    {
        "week": 24, "dow": 3,
        "title": "Work Stealing and Task-Based Parallelism Patterns",
        "topics": ["work stealing deque", "task DAG", "Intel TBB concept", "structured parallelism", "grain size tuning"],
        "tags": ["concurrency", "performance"],
        "refs": _refs("modernescpp_concurrency", "isocpp_guidelines"),
    },
    {
        "week": 24, "dow": 4,
        "title": "Hazard Pointers and Epoch-Based Reclamation Concepts",
        "topics": ["hazard pointers", "epoch-based reclamation", "RCU in userspace", "safe memory reclamation", "lock-free memory management"],
        "tags": ["concurrency", "systems"],
        "refs": _refs("modernescpp_memory_model", "modernescpp_concurrency"),
    },
    {
        "week": 24, "dow": 5,
        "title": "Designing a Thread-Safe Component: Full Walkthrough",
        "topics": ["thread-safe component design", "lock hierarchy", "API thread safety contract", "documentation of thread safety"],
        "tags": ["concurrency", "systems", "interviews"],
        "refs": _refs("isocpp_guidelines", "modernescpp_concurrency"),
    },
    # =========================================================
    # WEEK 25 – Final Stretch: Deep Review and Integration
    # =========================================================
    {
        "week": 25, "dow": 1,
        "title": "Move Semantics & Value Categories: Full Mastery Review",
        "topics": ["move semantics review", "forwarding references", "copy elision review", "string/vector move complexity"],
        "tags": ["cpp_core"],
        "refs": _refs("cppreference_move", "modernescpp_move", "isocpp_guidelines"),
    },
    {
        "week": 25, "dow": 2,
        "title": "Template Mastery: Concepts, SFINAE, and Type Traits Review",
        "topics": ["template review", "concepts vs SFINAE", "type traits mastery", "template error messages"],
        "tags": ["cpp_core", "stl"],
        "refs": _refs("cppreference_templates", "cppreference_concepts", "modernescpp_templates"),
    },
    {
        "week": 25, "dow": 3,
        "title": "Concurrency Mastery: Memory Model, Atomics, and Safe Patterns Review",
        "topics": ["concurrency review", "memory order review", "common concurrency bugs", "safe pattern checklist"],
        "tags": ["concurrency"],
        "refs": _refs("modernescpp_memory_model", "cppreference_atomic", "modernescpp_concurrency"),
    },
    {
        "week": 25, "dow": 4,
        "title": "Performance Mastery: Cache, SIMD, and Lock-Free Review",
        "topics": ["performance review", "cache optimization checklist", "SIMD auto-vectorization review", "benchmarking results interpretation"],
        "tags": ["performance"],
        "refs": _refs("agner_fog", "isocpp_guidelines"),
    },
    {
        "week": 25, "dow": 5,
        "title": "Interview Readiness: C++ Oral Interview Simulation",
        "topics": ["mock interview questions", "live coding preparation", "system design prep", "explain complex concepts clearly"],
        "tags": ["interviews"],
        "refs": _refs("isocpp_guidelines", "herb_sutter_blog", "scott_meyers_effective"),
    },
    # =========================================================
    # WEEK 26 – Final Week: Project, Synthesis, and Next Steps
    # =========================================================
    {
        "week": 26, "dow": 1,
        "title": "Putting It All Together: Design a Rec System Scoring Component",
        "topics": ["end-to-end design", "component interface", "thread safety", "performance profiling plan", "testing strategy"],
        "tags": ["systems", "performance", "interviews"],
        "refs": _refs("isocpp_guidelines", "herb_sutter_blog"),
    },
    {
        "week": 26, "dow": 2,
        "title": "C++23 Overview: What's New and What to Watch",
        "topics": ["C++23 features", "std::expected", "std::flat_map", "std::mdspan", "deducing this", "C++26 preview"],
        "tags": ["cpp_core"],
        "refs": _refs("cppreference_ranges", "isocpp_blog"),
    },
    {
        "week": 26, "dow": 3,
        "title": "Recommended Reading, Learning Resources, and Next Steps",
        "topics": ["Effective Modern C++", "C++ Concurrency in Action", "The C++ Programming Language", "CppCon talks", "ongoing learning"],
        "tags": ["cpp_core"],
        "refs": _refs("cppcon_talks", "scott_meyers_effective", "herb_sutter_blog", "isocpp_blog"),
    },
    {
        "week": 26, "dow": 4,
        "title": "Comprehensive Review: Core Concepts Rapid-Fire",
        "topics": ["rapid review all topics", "value categories", "RAII", "templates", "concurrency", "performance"],
        "tags": ["cpp_core", "interviews"],
        "refs": _refs("isocpp_guidelines", "isocpp_faq"),
    },
    {
        "week": 26, "dow": 5,
        "title": "Graduation Day: Mock Technical Screen + What to Expect on the Job",
        "topics": ["mock technical screen", "what C++ teams expect", "code style in production", "onboarding tips"],
        "tags": ["interviews", "systems"],
        "refs": _refs("isocpp_guidelines", "herb_sutter_blog"),
    },
]


def _build_curriculum() -> list[LessonDay]:
    """Build the full 26-week curriculum including review and rest days."""
    days: list[LessonDay] = []
    lesson_iter = iter(_LESSON_DATA)
    abs_index = 1

    for week_data in _LESSON_DATA:
        pass  # just validate structure

    # Reset and rebuild properly
    lesson_idx = 0
    # Track week -> lesson titles for review generation
    week_titles: dict[int, list[str]] = {}

    for entry in _LESSON_DATA:
        w = entry["week"]
        if w not in week_titles:
            week_titles[w] = []
        week_titles[w].append(entry["title"])

    abs_index = 1
    lesson_idx = 0

    for week_num in range(1, 27):
        # Days 1-5: lessons
        for dow in range(1, 6):
            if lesson_idx < len(_LESSON_DATA):
                e = _LESSON_DATA[lesson_idx]
                days.append(LessonDay(
                    day_index=abs_index,
                    week=week_num,
                    day_in_week=dow,
                    day_type="lesson",
                    title=e["title"],
                    topics=e["topics"],
                    focus_tags=e["tags"],
                    references=e["refs"],
                ))
                lesson_idx += 1
                abs_index += 1

        # Day 6: review
        review_titles = week_titles.get(week_num, [])
        days.append(LessonDay(
            day_index=abs_index,
            week=week_num,
            day_in_week=6,
            day_type="review",
            title=f"Week {week_num} Review & Quiz",
            topics=["spaced repetition", "review", "quiz"],
            focus_tags=["cpp_core"],
            references=[REF["isocpp_guidelines"]],
            review_of=review_titles,
        ))
        abs_index += 1

        # Day 7: rest/challenge
        days.append(LessonDay(
            day_index=abs_index,
            week=week_num,
            day_in_week=7,
            day_type="rest",
            title=f"Week {week_num} Practice Challenge",
            topics=["practice", "coding challenge"],
            focus_tags=["interviews"],
            references=[REF["isocpp_guidelines"]],
            review_of=review_titles,
        ))
        abs_index += 1

    return days


# Module-level cached curriculum
CURRICULUM: list[LessonDay] = _build_curriculum()
TOTAL_DAYS = len(CURRICULUM)  # 26 * 7 = 182


def get_day(day_index: int) -> LessonDay:
    """Get a lesson day by 1-based index (wraps after TOTAL_DAYS)."""
    idx = ((day_index - 1) % TOTAL_DAYS)
    return CURRICULUM[idx]


def get_week_summary(week: int) -> list[LessonDay]:
    """Return all 7 days for a given week."""
    return [d for d in CURRICULUM if d.week == week]


def filter_by_focus(focus_tags: list[str]) -> list[LessonDay]:
    """Return lesson days matching any of the given focus tags."""
    if not focus_tags:
        return CURRICULUM
    tag_set = set(focus_tags)
    return [d for d in CURRICULUM if tag_set.intersection(d.focus_tags)]


def get_curriculum_outline() -> str:
    """Return an HTML outline of the curriculum safe for Telegram HTML parse mode."""
    from html import escape
    lines = ["<b>6-Month C++ Curriculum (26 Weeks)</b>\n"]
    for day in CURRICULUM:
        if day.day_in_week == 1:
            lines.append(f"\n<b>Week {day.week}</b>")
        if day.day_type == "lesson":
            lines.append(f"  Day {day.day_in_week}: {escape(day.title)}")
        elif day.day_type == "review":
            lines.append(f"  Day {day.day_in_week}: Review &amp; Quiz")
        elif day.day_type == "rest":
            lines.append(f"  Day {day.day_in_week}: Practice Challenge")
    return "\n".join(lines)
