package com.safevision.ai.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.safevision.ai.data.model.GuidanceEventType
import com.safevision.ai.data.model.Route
import com.safevision.ai.ui.theme.*
import com.safevision.ai.ui.viewmodel.MainViewModel
import com.safevision.ai.ui.viewmodel.SafeVisionUiState

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun NavigationScreen(
    viewModel: MainViewModel,
    uiState: SafeVisionUiState,
    onBack: () -> Unit
) {
    val guidance = uiState.activeGuidance
    val selectedRoute = uiState.selectedRoute

    Scaffold(
        topBar = {
            TopAppBar(
                title = {
                    Text(
                        guidance?.destinationName ?: "Safe Path Navigation",
                        style = MaterialTheme.typography.titleLarge,
                        fontWeight = FontWeight.Bold
                    )
                },
                navigationIcon = {
                    IconButton(onClick = onBack) {
                        Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Back to Main Menu", tint = TextPrimary)
                    }
                },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = DarkSurface,
                    titleContentColor = TextPrimary
                )
            )
        },
        containerColor = DarkBackground
    ) { padding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding)
                .padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp)
        ) {
            // 1. Current Maneuver Guidance Card (Large Text & High Contrast)
            Card(
                modifier = Modifier
                    .fillMaxWidth()
                    .semantics {
                        contentDescription = "Current turn instruction: ${guidance?.instruction ?: "Proceeding to destination"}"
                    },
                colors = CardDefaults.cardColors(
                    containerColor = when (guidance?.eventType) {
                        GuidanceEventType.TURN_NOW -> AccentSecondary
                        GuidanceEventType.ARRIVED -> AccentSuccess.copy(alpha = 0.25f)
                        GuidanceEventType.OFF_ROUTE -> AccentEmergency.copy(alpha = 0.25f)
                        else -> DarkSurface
                    }
                ),
                shape = RoundedCornerShape(16.dp)
            ) {
                Column(
                    modifier = Modifier.padding(20.dp),
                    horizontalAlignment = Alignment.Start
                ) {
                    val isTurnNow = guidance?.eventType == GuidanceEventType.TURN_NOW
                    val instructionColor = if (isTurnNow) TextOnAccent else TextPrimary

                    val headerText = when (guidance?.eventType) {
                        GuidanceEventType.TURN_NOW -> "TURN NOW"
                        GuidanceEventType.APPROACH_WARNING -> "APPROACHING TURN"
                        GuidanceEventType.ARRIVED -> "ARRIVED AT DESTINATION"
                        GuidanceEventType.OFF_ROUTE -> "OFF ROUTE — REROUTING..."
                        else -> if (guidance != null && guidance.totalSteps > 0) "STEP ${guidance.currentStepIndex + 1} OF ${guidance.totalSteps}" else "NEXT STEP"
                    }

                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Icon(
                                if (guidance?.eventType == GuidanceEventType.ARRIVED) Icons.Default.CheckCircle else Icons.Default.Navigation,
                                contentDescription = null,
                                tint = if (isTurnNow) TextOnAccent else AccentPrimary,
                                modifier = Modifier.size(36.dp)
                            )
                            Spacer(Modifier.width(12.dp))
                            Text(
                                headerText,
                                fontWeight = FontWeight.Bold,
                                fontSize = 18.sp,
                                color = if (isTurnNow) TextOnAccent else AccentPrimary
                            )
                        }

                        if (uiState.isOfflineNavigationFallback) {
                            Surface(
                                color = AccentSecondary.copy(alpha = 0.2f),
                                shape = RoundedCornerShape(6.dp)
                            ) {
                                Text(
                                    "OFFLINE GUIDANCE",
                                    color = AccentSecondary,
                                    fontSize = 11.sp,
                                    fontWeight = FontWeight.Bold,
                                    modifier = Modifier.padding(horizontal = 6.dp, vertical = 2.dp)
                                )
                            }
                        }
                    }

                    Spacer(Modifier.height(12.dp))

                    Text(
                        guidance?.instruction ?: "Follow the safest accessible walkway.",
                        fontSize = 24.sp,
                        fontWeight = FontWeight.Bold,
                        lineHeight = 32.sp,
                        color = instructionColor
                    )

                    Spacer(Modifier.height(12.dp))

                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        if (guidance != null && guidance.distanceToNextStep > 0) {
                            Text(
                                "Next turn: ${guidance.distanceToNextStep.toInt()} m",
                                fontSize = 16.sp,
                                fontWeight = FontWeight.SemiBold,
                                color = if (isTurnNow) TextOnAccent else AccentPrimary
                            )
                        }
                        if (guidance != null && guidance.remainingDistanceMeters > 0) {
                            val remText = if (guidance.remainingDistanceMeters >= 1000.0) {
                                String.format("%.1f km", guidance.remainingDistanceMeters / 1000.0)
                            } else {
                                "${guidance.remainingDistanceMeters.toInt()} m"
                            }
                            Text(
                                "Remaining: $remText",
                                fontSize = 15.sp,
                                color = if (isTurnNow) TextOnAccent else TextSecondary
                            )
                        } else if (selectedRoute != null) {
                            Text(
                                "Total: ${selectedRoute.distanceText} (${selectedRoute.durationText})",
                                fontSize = 15.sp,
                                color = if (isTurnNow) TextOnAccent else TextSecondary
                            )
                        }
                    }
                }
            }


            // 2. Candidate Routes Accessibility Breakdown
            Text(
                "Route Safety & Accessibility Comparison",
                style = MaterialTheme.typography.titleMedium,
                fontWeight = FontWeight.Bold,
                color = AccentPrimary
            )

            LazyColumn(
                modifier = Modifier.weight(1f),
                verticalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                items(uiState.candidateRoutes) { route ->
                    RouteScoreCard(route = route, isSelected = route.routeId == selectedRoute?.routeId)
                }
            }

            // 3. Stop Navigation Action Button
            Button(
                onClick = {
                    viewModel.stopNavigation()
                    onBack()
                },
                modifier = Modifier
                    .fillMaxWidth()
                    .height(64.dp)
                    .semantics { contentDescription = "Stop Navigation button" },
                shape = RoundedCornerShape(12.dp),
                colors = ButtonDefaults.buttonColors(containerColor = AccentEmergency)
            ) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Icon(Icons.Default.Stop, contentDescription = null, modifier = Modifier.size(28.dp))
                    Spacer(Modifier.width(8.dp))
                    Text("STOP NAVIGATION", fontSize = 20.sp, fontWeight = FontWeight.Bold)
                }
            }
        }
    }
}

@Composable
fun RouteScoreCard(route: Route, isSelected: Boolean) {
    val cardColor = if (isSelected) AccentPrimary.copy(alpha = 0.15f) else DarkSurface
    val borderColor = if (isSelected) AccentPrimary else DarkSurfaceVariant

    Card(
        modifier = Modifier
            .fillMaxWidth()
            .semantics {
                contentDescription = "Route ${route.routeId}: score ${route.accessibilityScore} out of 100. ${if (isSelected) "Selected as safest path." else ""}"
            },
        colors = CardDefaults.cardColors(containerColor = cardColor),
        shape = RoundedCornerShape(12.dp),
        border = CardDefaults.outlinedCardBorder().copy(brush = androidx.compose.ui.graphics.SolidColor(borderColor))
    ) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(16.dp),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Column(modifier = Modifier.weight(1f)) {
                Text(
                    "Route ${route.routeId} (${route.summary.ifBlank { "Walkway" }})",
                    fontSize = 18.sp,
                    fontWeight = FontWeight.Bold,
                    color = TextPrimary
                )
                Spacer(Modifier.height(4.dp))
                Text(
                    "${route.distanceText} • ${route.durationText}",
                    fontSize = 14.sp,
                    color = TextSecondary
                )
            }

            Column(horizontalAlignment = Alignment.End) {
                Surface(
                    color = AccentSuccess.copy(alpha = 0.2f),
                    shape = RoundedCornerShape(8.dp)
                ) {
                    Text(
                        "Score: ${route.accessibilityScore}/100",
                        color = AccentSuccess,
                        fontWeight = FontWeight.ExtraBold,
                        fontSize = 16.sp,
                        modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp)
                    )
                }
                if (isSelected) {
                    Spacer(Modifier.height(4.dp))
                    Text(
                        "SAFEST PATH",
                        color = AccentPrimary,
                        fontSize = 12.sp,
                        fontWeight = FontWeight.Bold
                    )
                }
            }
        }
    }
}
