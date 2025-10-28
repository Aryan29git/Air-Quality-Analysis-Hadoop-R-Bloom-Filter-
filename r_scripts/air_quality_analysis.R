# Load required libraries
library(dplyr)
library(ggplot2)
library(bloom)

# Function to create and use Bloom filter
create_bloom_filter <- function(data, expected_size = 1000, false_positive_rate = 0.01) {
  bloom_filter <- bloom.create(n = expected_size, p = false_positive_rate)
  
  # Add elements to the Bloom filter
  for (element in data) {
    bloom.insert(bloom_filter, as.character(element))
  }
  
  return(bloom_filter)
}

# Function to analyze air quality data
analyze_air_quality <- function(input_file) {
  # Read the processed data from Hadoop
  data <- read.csv(input_file, sep="\t", 
                  col.names=c("location", "parameter", "avg", "max", "min"))
  
  # Create Bloom filter for locations
  locations_filter <- create_bloom_filter(unique(data$location))
  
  # Analyze data
  summary_stats <- data %>%
    group_by(parameter) %>%
    summarize(
      avg_value = mean(avg),
      max_value = max(max),
      min_value = min(min)
    )
  
  # Create visualizations
  plot_trends <- ggplot(data, aes(x=location, y=avg, fill=parameter)) +
    geom_bar(stat="identity", position="dodge") +
    theme_minimal() +
    theme(axis.text.x = element_text(angle = 45, hjust = 1)) +
    labs(title="Average Air Quality Parameters by Location",
         x="Location", y="Average Value")
  
  # Save plot
  ggsave("air_quality_trends.png", plot_trends, width=10, height=6)
  
  # Return results
  return(list(
    summary_stats = summary_stats,
    locations_filter = locations_filter
  ))
}

# Export the functions
export_results <- function(results) {
  write.csv(results$summary_stats, "summary_stats.csv", row.names=FALSE)
  saveRDS(results$locations_filter, "locations_filter.rds")
}