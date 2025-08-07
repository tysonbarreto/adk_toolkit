# Create the Refinement Loop Agent




# refinement_loop = LoopAgent(
#     name="PostRefinementLoop",
#     max_iterations=10,
#     sub_agents=[
#         post_reviewer,
#         post_refiner,
#     ],
#     description="Iteratively reviews and refines a LinkedIn post until quality requirements are met",
# )

# # Create the Sequential Pipeline
# root_agent = SequentialAgent(
#     name="LinkedInPostGenerationPipeline",
#     sub_agents=[
#         initial_post_generator,  # Step 1: Generate initial post
#         refinement_loop,  # Step 2: Review and refine in a loop
#     ],
#     description="Generates and refines a LinkedIn post through an iterative review process",
# )