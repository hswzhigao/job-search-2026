import java.util.HashMap;
import java.util.Map;

class MutableKeyDemo {
    static final class CandidateKey {
        int id;
        CandidateKey(int id) { this.id = id; }
        @Override public int hashCode() { return id; }
        @Override public boolean equals(Object other) {
            return other instanceof CandidateKey key && id == key.id;
        }
    }

    public static void main(String[] args) {
        var key = new CandidateKey(1);
        Map<CandidateKey, String> cache = new HashMap<>();
        cache.put(key, "candidate-1");
        System.out.println("before: " + cache.get(key));
        key.id = 2;
        System.out.println("after: " + cache.get(key));
        System.out.println("entry count: " + cache.size());
    }
}
