= Methods

== Regression

This regression portion of this projects fits two instances of three types of models. A baseline linear regression model, a point-prediction neural network, and a probabilistic neural network. All three models predict the weather-normalized energy-use intensity (`EUI_WN`) of a building given a set of covariates describing the building. For modeling purposes, this response is log-transformed and standardized before training. There are four datasets used for this part of the project. A full training set, a training set with a single instance of each building, a test set, and a final holdout set. These sets will be described more in the experimental design portion of this report. 

The linear regression has a single linear layer with one output per observation. It has the form

$
  y = beta_0 + X beta
$

which represents the standardized log-transformed response. For all model estimates, back-transformation is required to return to the original scale. 

Following the rubric, this model uses mean squared error as the loss function. For model evaluation, root mean squared error (RMSE) and mean absolute error (MAE) are calculated for both the test and holdout sets. For optimization, the SGD optimizer was used. The model was given a learning rate of 0.02 and 3000 epochs. 

The point-prediction neural network has an architecture with two hidden layers, each with a ReLU activation function 

$
  f(x) = max(0, x).
$

The first hidden layer has 64 neurons, the second has 32 neurons and there is a single output layer. It is fit using the same mean squared error loss function. This model uses the same learning rate, epochs and optimizer as the linear regression model. 


The probabilistic neural network has the same overall architecture as the point-prediction model, but has two outputs instead of one. These outputs represent the conditional mean and log-variance of a Gaussian distribution. The log-variance is exponentiated to obtain the variance, ensuring that it is strictly positive. Additionally, PyTorch's Gaussian negative log-likelihood loss applies a minimum variance threshold (`eps`) during loss calculation to prevent numerical instability @gaussianNLL. This model is useful because it provides an estimate of both the expected response and its associated uncertainty, allowing the construction of prediction intervals rather than only point predictions. This model uses the same learning rate, number of epochs, and optimizer as the other two models.

For model evaluation, predictions are transformed back to the original EUI scale by first reversing the response standardization and then exponentiating to undo the logarithmic transformation. For the linear regression and point-prediction neural network, this involves simply applying the inverse transformation to the predicted values. 

For the probabilistic neural network, the lognormal expectation formula is used instead, incorporating the predicted variance to account for the difference between the conditional median and arithmetic mean on the original scale. This ensures that all point predictions and evaluation metrics are reported in the original EUI units (kBtu/sf). For reference, the expected value of a lognormal random variable can be represented as

$
  E[X] = exp(mu + sigma^2/2)
$

and incorporating the standardization components gives us

$
  hat(Y_i) = exp((y_("mean") + y_("std") mu ) + ((sigma^2 y_("std")^2)/2))
$

where $y_("mean")$ and $y_("std")$ represent the mean and standard deviation of the log response from the training data. 

The variance is not back-transformed to the original scale at all. It's used to calculate the prediction intervals, but the formula for the variance is a lot more cumbersome and as such was ignored in this project. To get the prediction intervals on the original scale the following formula is applied

$
  [
    exp(y_("mean") + y_("std") (mu - z sqrt(sigma^2))),
    exp(y_("mean") + y_("std") (mu + z sqrt(sigma^2)))
  ]
$

where $z$ represents the critical value of the standard normal at a given significance level. 

== Classification

The classification portion of this project tightly follows the rubric. Three models were fit. A baseline logistic regression model, a neural network classifier, and lastly a temperature calibrated neural network classifier. For the logistic regression model, there are three key components. First, there is a single linear layer that returns a single logit per observation. It is of the form

$
z = beta_0 + X beta
$

From the logits, a sigmoid function is used to convert to the probability space. In other words, we move from $RR arrow [0,1]$. The sigmoid activation function is represented as

$
  f(x) = 1/(1 + e^(-x))
$

The loss function used was binary cross entropy. The pytorch function `BCEWithLogitsLoss()` actually has the sigmoid function built into it. According to the documentation, this is more stable than separating the steps as it can take advantage of the log-sum-exp trick. So during model training the sigmoid function is not called directly. However, conversion from logits to probabilities outside of training does use the sigmoid function. 

For converting from probabilities to actual predictions, a threshold of $0.7$ was utilized. This was selected as it showed an improvement in prediction metrics over a $0.5$ threshold. 

In this project, a true label is poisonous and false is edible.  A learning rate of 0.1 was used across 1500 epochs. 

For the two neural network classifier, almost everything about them is identical. To start with the architecture, there are two hidden layers with 32 neurons and ReLU activation functions.

The output layer returns a single logit per observation. This architecture can be represented as

$
  underbrace(I, "Input Features") arrow underbrace(32, "Hidden Layer 1") arrow underbrace(32, "Hidden Layer 2") arrow underbrace(1, "Output Logit")
$

The same loss function, `BCEWithLogitsLoss()`, is used here. The rest of the process is identical to the logistic regression. As for temperature scaling, a separate calibration split was saved that is $15%$ of the total row count. The trained neural network is used to find the positive temperature scalar that optimizes the negative log likelihood against the calibration set. This process does not retrain the model, it simply scales the logit outputs. This is done before conversion to probabilities. 