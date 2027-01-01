#include <vector>
#include "sample.h"
#include "util/text.h"
#ifndef SAMPLE_CPP
#define BAD(x) void x() {
#if 0
#include "dead.h"
void dead() {
#endif
#endif

// void hidden() {}
static const char* kRaw = R"x(void fake() { )" )x";
const long kBig = 1'000'000;

namespace demo {

extern "C" {
int c_entry(int argc, char** argv) { return argc; }
}

struct Point {
  int x{0}, y{0};
  int sum() const noexcept { return x + y; }
};

class API_EXPORT Widget final : public Base<std::vector<int>> {
 public:
  Widget() : items_{}, size_(0) {}
  ~Widget();
  virtual void draw() const = 0;
  bool operator==(const Widget& other) const { return other.size_ == size_; }
  template <typename T>
  T get(int index) const {
    if (index < 0) { return T(); }
    return static_cast<T>(items_->at(index));
  }

 private:
  std::vector<int> items_;
  int size_;
};

Widget::~Widget() {
  for (auto& item : items_) { release(item); }
}

std::string Widget::name(int a) ABSL_LOCKS_EXCLUDED(mu_) {
  auto f = [](int v) { return v; };
  return std::to_string(f(a));
}

TEST(Suite, Name) { EXPECT(1); }

void prototype(int a);
DEMO_END_NAMESPACE

TEST(Suite, Other) { EXPECT(2); }

}  // namespace demo

typedef struct {
  int value;
} Holder;
