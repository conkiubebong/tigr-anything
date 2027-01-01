using System;
using static Demo.Util.Maths;
using Alias = Demo.Util.Strings;
using Demo.Model;

namespace Demo.App;

#if DEBUG
public partial class Sample<T> : Base where T : new()
{
#else
public partial class Sample<T>
{
#endif
    // void Hidden() {}
    private const string Path = @"c:\"" { ";
    private const string Raw = """
        void Fake() { " }
        """;
    public int Count { get; set; } = 1;
    public (int, string) Pair;
    public event Action<int> Changed;

    public Sample() : base() { }

    [Obsolete("}")]
    public async Task<List<T>> LoadAsync<K>(K key, int limit = 10)
    {
        using (var stream = Open()) { }
        lock (this) { Changed?.Invoke($"{key}}} {Format("{")}".Length); }
        return new List<T>();
    }

    public override string ToString() => $@"{Count} ""x""";

    void IDisposable.Dispose() { }

    public static Sample<T> operator +(Sample<T> a, Sample<T> b) => a;

    public record Point(int X, int Y);

    public enum Mode { A, B = 2 }
}

public interface IRunner
{
    void Run(string[] args);
}
