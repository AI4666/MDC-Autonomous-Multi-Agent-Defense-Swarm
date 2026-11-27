import numpy as np

class LinearClassifier:
    """
    Softmax Regression (Multinomial Logistic Regression) with Mini-Batch SGD.
    Classifies flattened image feature vectors into discrete categorical classes.
    """
    def __init__(self, lr=0.1, epochs=200, batch=16, random_state=None):
        self.lr = lr
        self.epochs = epochs
        self.batch = batch
        self.random_state = random_state
        self.W = None
        self.b = None
        self.loss_history = []

    def _softmax(self, z):
        """Numerically stable softmax activation."""
        z_shifted = z - z.max(axis=1, keepdims=True)
        e = np.exp(z_shifted)
        return e / (e.sum(axis=1, keepdims=True) + 1e-9)

    def _cross_entropy_loss(self, P, Y):
        """Categorical cross-entropy loss."""
        eps = 1e-9
        return -np.mean(np.sum(Y * np.log(P + eps), axis=1))

    def fit(self, X, y):
        """
        Train the linear/softmax model using mini-batch SGD.
        
        Args:
            X (np.ndarray): Training features of shape (N, d).
            y (np.ndarray): Training labels of shape (N,).
        """
        if self.random_state is not None:
            np.random.seed(self.random_state)
            
        n, d = X.shape
        k = int(y.max() + 1)
        self.W = np.random.randn(d, k) * 0.01
        self.b = np.zeros(k, dtype=np.float32)
        self.loss_history = []

        for epoch in range(self.epochs):
            # Optional epoch shuffle for SGD stability
            perm = np.random.permutation(n)
            X_shuffled = X[perm]
            y_shuffled = y[perm]
            
            epoch_loss = 0.0
            num_batches = 0

            for i in range(0, n, self.batch):
                Xb = X_shuffled[i:i + self.batch]
                yb = y_shuffled[i:i + self.batch]
                if len(Xb) == 0:
                    continue

                logits = Xb @ self.W + self.b
                P = self._softmax(logits)
                Y = np.eye(k)[yb]

                loss = self._cross_entropy_loss(P, Y)
                epoch_loss += loss
                num_batches += 1

                # Gradient computation
                gradW = (Xb.T @ (P - Y)) / len(Xb)
                gradb = (P - Y).mean(axis=0)

                # Parameter update
                self.W -= self.lr * gradW
                self.b -= self.lr * gradb

            if num_batches > 0:
                self.loss_history.append(epoch_loss / num_batches)

    def predict_proba(self, X):
        """Compute posterior class probabilities for input features."""
        logits = X @ self.W + self.b
        return self._softmax(logits)

    def predict(self, X):
        """Predict class labels with highest probability."""
        return self.predict_proba(X).argmax(axis=1)

    def score(self, X, y):
        """Compute mean classification accuracy."""
        return (self.predict(X) == y).mean()
