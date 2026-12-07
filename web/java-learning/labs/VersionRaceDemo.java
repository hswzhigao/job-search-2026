import java.util.concurrent.CompletableFuture;
import java.util.concurrent.atomic.AtomicReference;

class VersionRaceDemo {
    record Score(long version, Integer value) {}

    public static void main(String[] args) {
        var score = new AtomicReference<>(new Score(2, null));
        var releaseOldRequest = new CompletableFuture<Void>();
        var oldResult = releaseOldRequest.thenApplyAsync(ignored -> apply(score, 1, 60));
        boolean newApplied = apply(score, 2, 90);
        releaseOldRequest.complete(null);
        boolean oldApplied = oldResult.join();
        if (!newApplied || oldApplied || !score.get().equals(new Score(2, 90))) {
            throw new AssertionError("a stale result overwrote the current score");
        }
        System.out.println("updated=" + newApplied + ", stale=" + oldApplied + ", score=" + score.get());
    }

    static boolean apply(AtomicReference<Score> target, long expected, int value) {
        while (true) {
            Score current = target.get();
            if (current.version() != expected || current.value() != null) return false;
            if (target.compareAndSet(current, new Score(expected, value))) return true;
        }
    }
}
